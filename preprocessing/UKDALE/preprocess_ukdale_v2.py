import os
import tables
import json
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

# ==================== 1. UK-DALE 全局参数配置 ====================
H5_PATH = "ukdale.h5"
OUTPUT_DIR = "./ukdale_processed_data"

WINDOW_SIZE = 599          # 599 点 ≈ 60 分钟上下文（必须为奇数）
TRAIN_STRIDE = 16          # 训练集步长 16（对齐 PPT 第 4 页）
EVAL_STRIDE = 599          # 验证/测试集非重叠评估步长
MAX_GAP_SAMPLES = 5        # 短缺失插值上限（<= 5 个采样点，即 30 秒内做线性插值）

# UK-DALE 常见房屋与电表映射配置（可根据你的 .h5 实际 channel 调整）
UKDALE_CONFIG = {
    "building1": {
        "mains": "meter1",
        "appliances": {
            "fridge":          {"meter": "meter12",  "threshold": 50.0},
            "kettle":          {"meter": "meter10", "threshold": 500.0},
            "microwave":       {"meter": "meter13", "threshold": 200.0},
            "dishwasher":      {"meter": "meter6",  "threshold": 100.0},
            "washing_machine": {"meter": "meter5",  "threshold": 100.0},
        }
    },
    # 用于验证跨房屋泛化能力（Cross-house generalisation）
    "building2": {
        "mains": "meter1",
        "appliances": {
            "fridge":          {"meter": "meter14", "threshold": 50.0},
            "kettle":          {"meter": "meter8",  "threshold": 500.0},
            "microwave":       {"meter": "meter15", "threshold": 200.0},
            "dishwasher":      {"meter": "meter13", "threshold": 100.0},
            "washing_machine": {"meter": "meter12", "threshold": 100.0},
        }
    }
}

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ==================== 2. 读取 UK-DALE HDF5 时间序列（绕开 pandas read_hdf 字节串兼容问题） ====================
def load_ukdale_series(h5_path, building='building1', meter='meter1'):
    key = f'/{building}/elec/{meter}'
    try:
        with tables.open_file(h5_path, mode='r') as h5f:
            if f'{key}/table' in h5f:
                arr = h5f.get_node(f'{key}/table').read()
                raw_idx = arr['index']
                val_cols = [name for name in arr.dtype.names if name != 'index']
                raw_vals = arr[val_cols[0]]
            else:
                raw_idx = h5f.get_node(f'{key}/axis1').read()
                raw_vals = h5f.get_node(f'{key}/block0_values').read()
    except tables.NoSuchNodeError as e:
        raise KeyError(f"HDF5 中不存在节点: {key}") from e

    if len(raw_idx) == 0:
        return pd.Series(dtype=np.float32)

    if raw_vals.ndim > 1:
        raw_vals = raw_vals[:, 0]

    # 自动识别时间戳精度（NILMTK 默认存为 int64 纳秒）
    if np.issubdtype(raw_idx.dtype, np.datetime64):
        dt_index = pd.to_datetime(raw_idx)
    else:
        sample_ts = abs(int(raw_idx[0]))
        unit = 'ns' if sample_ts > 1e15 else ('ms' if sample_ts > 1e12 else 's')
        dt_index = pd.to_datetime(raw_idx, unit=unit)

    series = pd.Series(raw_vals.astype(np.float32), index=dt_index)
    # 去除重复时间戳并按升序排列
    series = series[~series.index.duplicated(keep='first')].sort_index()
    return series



# ==================== 3. 6秒重采样、短缺失插值与断电段隔离 ====================
def clean_and_align_ukdale(mains_s, app_s, sample_period='6s', max_power=10000):
    mains_s = mains_s.clip(lower=0, upper=max_power)
    app_s = app_s.clip(lower=0, upper=max_power)

    # 重采样至 6 秒网格，仅对 <= 5 点的短缺失插值，长断电保留 NaN 避免产生虚假连续数据
    mains_6s = mains_s.resample(sample_period).mean().interpolate(method='linear', limit=MAX_GAP_SAMPLES)
    app_6s = app_s.resample(sample_period).mean().interpolate(method='linear', limit=MAX_GAP_SAMPLES)

    df = pd.concat([mains_6s, app_6s], axis=1, keys=['mains', 'appliance'])
    valid_mask = df['mains'].notna() & df['appliance'].notna()
    # 遇到停电或传感器断连时自动切分连续片段 ID，防止滑动窗口跨越断电边界
    df['segment_id'] = (~valid_mask).cumsum()
    return df[valid_mask].copy()


# ==================== 4. 向量化 Seq2Point 滑动窗口构建 ====================
def create_sliding_windows(df, window_size=599, stride=16, on_threshold=50.0):
    assert window_size % 2 != 0, "Window size 必须为奇数"
    half_w = window_size // 2
    X_list, Y_power_list, Y_state_list = [], [], []

    for _, seg in df.groupby('segment_id'):
        if len(seg) < window_size:
            continue
        m_arr = seg['mains'].values.astype(np.float32)
        a_arr = seg['appliance'].values.astype(np.float32)

        windows = sliding_window_view(m_arr, window_shape=window_size)[::stride]
        targets = a_arr[half_w : len(a_arr) - half_w : stride]

        X_list.append(windows)
        Y_power_list.append(targets)
        Y_state_list.append((targets >= on_threshold).astype(np.int64))

    if not X_list:
        return (
            np.empty((0, window_size), dtype=np.float32),
            np.empty((0,), dtype=np.float32),
            np.empty((0,), dtype=np.int64)
        )

    return (
        np.concatenate(X_list, axis=0),
        np.concatenate(Y_power_list, axis=0),
        np.concatenate(Y_state_list, axis=0)
    )


# ==================== 5. 单电器端到端处理主函数 ====================
def process_ukdale_appliance(h5_path, building, mains_meter, app_name, app_meter, threshold):
    print(f"📦 [UK-DALE] 正在处理 {building} - {app_name} ({mains_meter} vs {app_meter})...")
    try:
        mains_s = load_ukdale_series(h5_path, building, mains_meter)
        app_s = load_ukdale_series(h5_path, building, app_meter)
    except KeyError as e:
        print(f"⚠️ 跳过 {building}/{app_name}，HDF5 中未找到节点: {e}")
        return

    df_clean = clean_and_align_ukdale(mains_s, app_s)

    # 严格按时间顺序 70% / 15% / 15% 切分（防时序窗口泄露）
    n = len(df_clean)
    train_end = int(n * 0.70)
    val_end = int(n * 0.85)

    train_df = df_clean.iloc[:train_end].copy()
    val_df = df_clean.iloc[train_end:val_end].copy()
    test_df = df_clean.iloc[val_end:].copy()

    # 仅基于训练集计算 Z-Score 统计量
    train_mean = float(train_df['mains'].mean())
    train_std = float(train_df['mains'].std()) + 1e-8

    for split_df in (train_df, val_df, test_df):
        split_df['mains'] = (split_df['mains'] - train_mean) / train_std

    X_train, Y_train, S_train = create_sliding_windows(train_df, WINDOW_SIZE, TRAIN_STRIDE, threshold)
    X_val, Y_val, S_val = create_sliding_windows(val_df, WINDOW_SIZE, EVAL_STRIDE, threshold)
    X_test, Y_test, S_test = create_sliding_windows(test_df, WINDOW_SIZE, EVAL_STRIDE, threshold)

    # 导出归一化统计参数（供后端 ONNX Runtime 推理时做一致的输入缩放）
    stats_path = os.path.join(OUTPUT_DIR, f"ukdale_{building}_{app_name}_stats.json")
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump({
            "dataset": "UK-DALE",
            "building": building,
            "appliance": app_name,
            "train_mean": train_mean,
            "train_std": train_std,
            "on_threshold_w": threshold
        }, f, indent=4)

    save_path = os.path.join(OUTPUT_DIR, f"ukdale_{building}_{app_name}.npz")
    np.savez_compressed(
        save_path,
        X_train=X_train, Y_train=Y_train, S_train=S_train,
        X_val=X_val,     Y_val=Y_val,     S_val=S_val,
        X_test=X_test,   Y_test=Y_test,   S_test=S_test
    )
    print(f"✅ [UK-DALE] {building}_{app_name} 完成！Train: {X_train.shape}, Val: {X_val.shape}, Test: {X_test.shape}")


if __name__ == "__main__":
    if not os.path.exists(H5_PATH):
        print(f"❌ 找不到 {H5_PATH}，请确认文件路径。")
        exit()

    # 默认处理 Building 1 的冰箱（与你原脚本一致），需要批量跑全屋或 Building 2 时取消注释即可
    b1_cfg = UKDALE_CONFIG["building1"]
    process_ukdale_appliance(
        H5_PATH, "building1", b1_cfg["mains"],
        "fridge", b1_cfg["appliances"]["fridge"]["meter"], b1_cfg["appliances"]["fridge"]["threshold"]
    )

    # 如需一键处理 Building 1 和 Building 2 的全部目标电器，可启用下方循环：
    # for b_name, cfg in UKDALE_CONFIG.items():
    #     for app_name, app_info in cfg["appliances"].items():
    #         process_ukdale_appliance(H5_PATH, b_name, cfg["mains"], app_name, app_info["meter"], app_info["threshold"])

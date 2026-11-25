import os
import json
import numpy as np
import pandas as pd
import tables
from numpy.lib.stride_tricks import sliding_window_view

# ==================== 1. REDD 全局参数配置 ====================
H5_PATH = "redd.h5"
OUTPUT_DIR = "./redd_processed_data"

WINDOW_SIZE = 599          # 统一重采样到 6s 网格，直接兼容 UK-DALE 的 599 窗口模型
TRAIN_STRIDE = 16
EVAL_STRIDE = 599
MAX_GAP_SAMPLES = 5

# REDD 常见房屋电表配置
# 注：美国家庭双火线供电，REDD 标准全屋总功率通常为 meter1 + meter2；若你的 h5 已合并可改为 ["meter1"]
REDD_CONFIG = {
    "building1": {
        "mains": ["meter1", "meter2"],
        "appliances": {
            "fridge":     {"meter": "meter5",  "threshold": 50.0},
            "dishwasher": {"meter": "meter6",  "threshold": 100.0},
            "microwave":  {"meter": "meter11", "threshold": 200.0},
        }
    },
    "building3": {
        "mains": ["meter1", "meter2"],
        "appliances": {
            "fridge":     {"meter": "meter7",  "threshold": 50.0},
            "dishwasher": {"meter": "meter9",  "threshold": 100.0},
            "microwave":  {"meter": "meter16", "threshold": 200.0},
        }
    }
}

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ==================== 2. 读取 REDD HDF5 时间序列（绕开 pandas read_hdf 兼容报错） ====================
def load_redd_series(h5_path, building='building1', meter='meter1'):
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
    series = series[~series.index.duplicated(keep='first')].sort_index()
    return series


def load_redd_mains(h5_path, building='building1', mains_meters=('meter1', 'meter2'), sample_period='6s', max_power=15000):
    """支持单电表或双分相主线（meter1 + meter2）合并计算全屋总功率"""
    if isinstance(mains_meters, str):
        mains_meters = [mains_meters]

    resampled_list = []
    for m in mains_meters:
        s = load_redd_series(h5_path, building, m).clip(lower=0, upper=max_power)
        s_6s = s.resample(sample_period).mean().interpolate(method='linear', limit=MAX_GAP_SAMPLES)
        resampled_list.append(s_6s)

    if len(resampled_list) == 1:
        return resampled_list[0]

    # 对齐时间轴后相加，任一主线断电则保留 NaN
    mains_df = pd.concat(resampled_list, axis=1)
    return mains_df.sum(axis=1, min_count=len(resampled_list))


# ==================== 3. 对齐与断电段隔离 ====================
def align_redd_streams(mains_6s, app_s, sample_period='6s', max_power=10000):
    app_s = app_s.clip(lower=0, upper=max_power)
    app_6s = app_s.resample(sample_period).mean().interpolate(method='linear', limit=MAX_GAP_SAMPLES)

    df = pd.concat([mains_6s, app_6s], axis=1, keys=['mains', 'appliance'])
    valid_mask = df['mains'].notna() & df['appliance'].notna()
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
def process_redd_appliance(h5_path, building, mains_meters, app_name, app_meter, threshold):
    print(f"📦 [REDD] 正在处理 {building} - {app_name} (Mains: {mains_meters} vs {app_meter})...")
    try:
        mains_6s = load_redd_mains(h5_path, building, mains_meters)
        app_s = load_redd_series(h5_path, building, app_meter)
    except KeyError as e:
        print(f"⚠️ 跳过 {building}/{app_name}，HDF5 中未找到节点: {e}")
        return

    df_clean = align_redd_streams(mains_6s, app_s)

    # 按时间顺序 70% / 15% / 15% 切分
    n = len(df_clean)
    train_end = int(n * 0.70)
    val_end = int(n * 0.85)

    train_df = df_clean.iloc[:train_end].copy()
    val_df = df_clean.iloc[train_end:val_end].copy()
    test_df = df_clean.iloc[val_end:].copy()

    # 仅使用训练集统计量做 Z-Score 标准化
    train_mean = float(train_df['mains'].mean())
    train_std = float(train_df['mains'].std()) + 1e-8

    for split_df in (train_df, val_df, test_df):
        split_df['mains'] = (split_df['mains'] - train_mean) / train_std

    X_train, Y_train, S_train = create_sliding_windows(train_df, WINDOW_SIZE, TRAIN_STRIDE, threshold)
    X_val, Y_val, S_val = create_sliding_windows(val_df, WINDOW_SIZE, EVAL_STRIDE, threshold)
    X_test, Y_test, S_test = create_sliding_windows(test_df, WINDOW_SIZE, EVAL_STRIDE, threshold)

    stats_path = os.path.join(OUTPUT_DIR, f"redd_{building}_{app_name}_stats.json")
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump({
            "dataset": "REDD",
            "building": building,
            "appliance": app_name,
            "mains_meters": list(mains_meters) if not isinstance(mains_meters, str) else [mains_meters],
            "train_mean": train_mean,
            "train_std": train_std,
            "on_threshold_w": threshold
        }, f, indent=4)

    save_path = os.path.join(OUTPUT_DIR, f"redd_{building}_{app_name}.npz")
    np.savez_compressed(
        save_path,
        X_train=X_train, Y_train=Y_train, S_train=S_train,
        X_val=X_val,     Y_val=Y_val,     S_val=S_val,
        X_test=X_test,   Y_test=Y_test,   S_test=S_test
    )
    print(f"✅ [REDD] {building}_{app_name} 完成！Train: {X_train.shape}, Val: {X_val.shape}, Test: {X_test.shape}")


if __name__ == "__main__":
    if not os.path.exists(H5_PATH):
        print(f"❌ 找不到 {H5_PATH}，请确认文件路径。")
        exit()

    # 默认处理 Building 1 的冰箱
    b1_cfg = REDD_CONFIG["building1"]
    process_redd_appliance(
        H5_PATH, "building1", b1_cfg["mains"],
        "fridge", b1_cfg["appliances"]["fridge"]["meter"], b1_cfg["appliances"]["fridge"]["threshold"]
    )

    # 如需批量处理 REDD 多个房屋与电器，启用下方循环即可：
    # for b_name, cfg in REDD_CONFIG.items():
    #     for app_name, app_info in cfg["appliances"].items():
    #         process_redd_appliance(H5_PATH, b_name, cfg["mains"], app_name, app_info["meter"], app_info["threshold"])

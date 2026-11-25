import os
import json
import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import GroupShuffleSplit

# ==================== 1. 配置参数（与 whited_v2 保持张量形状完全一致） ====================
DATA_DIR = "./data/2017"
META_PATH = "./data/meta_2017.json"
OUTPUT_DIR = "./plaid_processed_data"
PRE_TRIGGER = 500          # 通电前保留 500 点
POST_TRIGGER = 2000        # 通电后保留 2000 点（30kHz 下约 66.7ms，覆盖 4 个完整 60Hz 交流周期）

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ==================== 2. 单样本瞬态定位与物理特征提取 ====================
def process_plaid_waveform(current_1d, voltage_1d):
    # 一阶差分定位通电冲击中心（替代原本盲切 iloc[:3000]）
    diff_sig = np.abs(np.diff(current_1d))
    trig = int(np.argmax(diff_sig))

    slice_len = PRE_TRIGGER + POST_TRIGGER
    start = max(0, trig - PRE_TRIGGER)
    end = start + slice_len
    if end > len(current_1d):
        end = len(current_1d)
        start = max(0, end - slice_len)

    curr_slice = current_1d[start:end]
    volt_slice = voltage_1d[start:end]

    # 在 Z-Score 标准化前提取 4 维物理量级特征（破解同拓扑电器混淆）
    active_curr = curr_slice[PRE_TRIGGER:]
    i_peak = float(np.max(np.abs(active_curr)))
    i_rms = float(np.sqrt(np.mean(active_curr ** 2)))
    crest_factor = float(i_peak / (i_rms + 1e-8))

    # 30kHz 下 60Hz 交流电 1 周期 = 500 点
    first_cycle_rms = float(np.sqrt(np.mean(active_curr[:500] ** 2)))
    steady_rms = float(np.sqrt(np.mean(current_1d[-3000:] ** 2))) + 1e-8
    inrush_ratio = float(first_cycle_rms / steady_rms)

    scale_feats = np.array([i_peak, i_rms, crest_factor, inrush_ratio], dtype=np.float32)

    # 样本级 Z-Score 标准化
    norm_curr = (curr_slice - np.mean(curr_slice)) / (np.std(curr_slice) + 1e-8)
    norm_volt = (volt_slice - np.mean(volt_slice)) / (np.std(volt_slice) + 1e-8)

    norm_wave = np.stack([norm_curr, norm_volt], axis=0).astype(np.float32)
    return norm_wave, scale_feats


# ==================== 3. 加载 PLAID 数据（修复无表头 CSV 读取与房屋分组） ====================
def load_plaid_data(meta_path, data_dir):
    with open(meta_path, 'r', encoding='utf-8') as f:
        meta_data = json.load(f)

    X_wave_list, X_scale_list, y_list, house_groups = [], [], [], []
    min_required_len = PRE_TRIGGER + POST_TRIGGER

    print(f"📦 开始解析 PLAID 元数据，共计 {len(meta_data)} 条记录...")
    for item in meta_data:
        instance_id = item.get('id')
        meta_info = item.get('meta', {})
        appliance_label = meta_info.get('appliance', {}).get('type')
        # 提取所在房屋编号（如 house1），用于防泄露分组切分
        house_id = str(meta_info.get('location') or f"{appliance_label}_{instance_id}")

        if not instance_id or not appliance_label:
            continue

        csv_path = os.path.join(data_dir, f"{instance_id}.csv")
        if not os.path.exists(csv_path):
            continue

        try:
            # 修正：PLAID 原始 CSV 无表头，必须指定 header=None 避免丢失首行采样点
            raw_arr = pd.read_csv(csv_path, header=None).values
            if raw_arr.shape[0] < min_required_len or raw_arr.shape[1] < 2:
                continue

            current_1d = raw_arr[:, 0].astype(np.float32)
            voltage_1d = raw_arr[:, 1].astype(np.float32)

            norm_wave, scale_feats = process_plaid_waveform(current_1d, voltage_1d)
            X_wave_list.append(norm_wave)
            X_scale_list.append(scale_feats)
            y_list.append(appliance_label)
            house_groups.append(house_id)
        except Exception as e:
            print(f"⚠️ 读取 {instance_id}.csv 失败: {e}")

    return (
        np.array(X_wave_list, dtype=np.float32),
        np.array(X_scale_list, dtype=np.float32),
        np.array(y_list),
        np.array(house_groups)
    )


# ==================== 4. 导出与 WHITED 兼容的前端 ECharts 指纹库 ====================
def export_web_fingerprints(X_wave, X_scale, y_labels, classes, output_dir, downsample_points=250):
    fingerprints = {}
    for cls_idx, cls_name in enumerate(classes):
        indices = np.where(y_labels == cls_idx)[0]
        if len(indices) == 0:
            continue
        idx = indices[0]
        wave, scale = X_wave[idx], X_scale[idx]
        step = max(1, wave.shape[1] // downsample_points)

        steady_v = np.round(wave[1, PRE_TRIGGER + 150::3], 4).tolist()
        steady_i = np.round(wave[0, PRE_TRIGGER + 150::3], 4).tolist()

        fingerprints[cls_name] = {
            "appliance": cls_name,
            "sample_count": int(len(indices)),
            "physical_metrics": {
                "peak_current": round(float(scale[0]), 4),
                "rms_current": round(float(scale[1]), 4),
                "crest_factor": round(float(scale[2]), 3),
                "inrush_ratio": round(float(scale[3]), 3)
            },
            "waveform_slice": {
                "indices": list(range(0, wave.shape[1], step)),
                "current": np.round(wave[0, ::step], 4).tolist(),
                "reconstructed_voltage": np.round(wave[1, ::step], 4).tolist()
            },
            "vi_trajectory": [[v, i] for v, i in zip(steady_v, steady_i)]
        }

    with open(os.path.join(output_dir, "plaid_web_fingerprints.json"), "w", encoding="utf-8") as f:
        json.dump(fingerprints, f, ensure_ascii=False, indent=2)


# ==================== 5. 主流程 ====================
def main():
    X_wave, X_scale, y_raw, house_groups = load_plaid_data(META_PATH, DATA_DIR)
    if len(X_wave) == 0:
        print("❌ 未加载到有效 PLAID 样本，请检查路径配置。")
        return

    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y_raw)

    with open(os.path.join(OUTPUT_DIR, "label_mapping.json"), "w", encoding='utf-8') as f:
        json.dump({int(i): l for i, l in enumerate(label_encoder.classes_)}, f, ensure_ascii=False, indent=4)

    # 按房屋分组切分（确保测试集房屋在训练集中从未出现过）
    gss1 = GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=42)
    train_idx, temp_idx = next(gss1.split(X_wave, y_encoded, groups=house_groups))

    gss2 = GroupShuffleSplit(n_splits=1, test_size=0.5, random_state=42)
    val_sub, test_sub = next(gss2.split(X_wave[temp_idx], y_encoded[temp_idx], groups=house_groups[temp_idx]))
    val_idx, test_idx = temp_idx[val_sub], temp_idx[test_sub]

    npz_save_path = os.path.join(OUTPUT_DIR, "plaid_dataset_v2.npz")
    np.savez_compressed(
        npz_save_path,
        X_train=X_wave[train_idx], X_scale_train=X_scale[train_idx], y_train=y_encoded[train_idx],
        X_val=X_wave[val_idx],     X_scale_val=X_scale[val_idx],     y_val=y_encoded[val_idx],
        X_test=X_wave[test_idx],   X_scale_test=X_scale[test_idx],   y_test=y_encoded[test_idx]
    )
    export_web_fingerprints(X_wave, X_scale, y_encoded, label_encoder.classes_, OUTPUT_DIR)
    print(f"🎉 PLAID v2 预处理完成！已保存至 {npz_save_path}")


if __name__ == "__main__":
    main()

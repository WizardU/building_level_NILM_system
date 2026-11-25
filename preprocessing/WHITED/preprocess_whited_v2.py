import os
import json
import numpy as np
import soundfile as sf
from scipy.signal import hilbert
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split, GroupShuffleSplit

DATA_DIR = "./DATEN"
OUTPUT_DIR = "./whited_processed_data"
RAW_LEN = 44100
PRE_TRIGGER = 500      # 通电前保留 500 点（看清起跳沿）
POST_TRIGGER = 2000    # 通电后保留 2000 点（覆盖 >2 个完整 50Hz 交流周期）
RAW_CURRENT_CH = 1
USE_DEVICE_HOLDOUT = True

os.makedirs(OUTPUT_DIR, exist_ok=True)


def process_single_waveform(current_1d):
    # 1. 一阶差分定位通电瞬间
    diff_sig = np.abs(np.diff(current_1d))
    transient_idx = int(np.argmax(diff_sig))

    slice_len = PRE_TRIGGER + POST_TRIGGER
    start = max(0, transient_idx - PRE_TRIGGER)
    end = start + slice_len
    if end > len(current_1d):
        end = len(current_1d)
        start = max(0, end - slice_len)
    raw_slice = current_1d[start:end]

    # 2. 在 Z-Score 归一化前提取物理量级特征（修复 Inrush Ratio 逻辑）
    active_part = raw_slice[PRE_TRIGGER:]  # 通电后的有效波形
    i_peak = float(np.max(np.abs(active_part)))
    i_rms = float(np.sqrt(np.mean(active_part ** 2)))
    crest_factor = float(i_peak / (i_rms + 1e-8))

    # 启动第1个周期(约882点)的RMS vs 1秒录音末尾稳态(最后4410点)的RMS
    first_cycle_rms = float(np.sqrt(np.mean(active_part[:882] ** 2)))
    steady_tail = current_1d[-4410:]
    steady_rms = float(np.sqrt(np.mean(steady_tail ** 2))) + 1e-8
    inrush_ratio = float(first_cycle_rms / steady_rms)

    scale_feats = np.array([i_peak, i_rms, crest_factor, inrush_ratio], dtype=np.float32)

    # 3. 先对完整 1 秒信号做希尔伯特变换，再截取切片（彻底消除两端翘起伪影）
    full_analytic = hilbert(current_1d)
    full_voltage = np.imag(full_analytic)

    mean = np.mean(raw_slice)
    std = np.std(raw_slice) + 1e-8
    norm_current = (raw_slice - mean) / std
    norm_voltage = (full_voltage[start:end] - np.mean(full_voltage[start:end])) / (np.std(full_voltage[start:end]) + 1e-8)

    norm_wave = np.stack([norm_current, norm_voltage], axis=0).astype(np.float32)
    return norm_wave, scale_feats


def load_whited_flac_data(data_dir):
    files = sorted([f for f in os.listdir(data_dir) if f.endswith('.flac')])
    X_wave_list, X_scale_list, y_list, device_groups = [], [], [], []

    for file_name in files:
        parts = file_name.replace('.flac', '').split('_')
        if len(parts) < 2:
            continue
        appliance_class = parts[0]
        device_id = f"{parts[0]}_{parts[1]}"
        try:
            waveform, _ = sf.read(os.path.join(data_dir, file_name))
            raw_current = waveform if waveform.ndim == 1 else waveform[:, min(RAW_CURRENT_CH, waveform.shape[1] - 1)]
            if len(raw_current) < RAW_LEN:
                continue
            norm_wave, scale_feats = process_single_waveform(raw_current[:RAW_LEN])
            X_wave_list.append(norm_wave)
            X_scale_list.append(scale_feats)
            y_list.append(appliance_class)
            device_groups.append(device_id)
        except Exception as e:
            print(f"⚠️ 跳过 {file_name}: {e}")

    return (
        np.array(X_wave_list, dtype=np.float32),
        np.array(X_scale_list, dtype=np.float32),
        np.array(y_list),
        np.array(device_groups)
    )


def export_web_fingerprints(X_wave, X_scale, y_labels, classes, output_dir, downsample_points=250):
    fingerprints = {}
    for cls_idx, cls_name in enumerate(classes):
        indices = np.where(y_labels == cls_idx)[0]
        if len(indices) == 0:
            continue
        idx = indices[0]
        wave, scale = X_wave[idx], X_scale[idx]
        step = max(1, wave.shape[1] // downsample_points)
        curr_ds = np.round(wave[0, ::step], 4).tolist()
        volt_ds = np.round(wave[1, ::step], 4).tolist()

        # V-I 轨迹取通电稳定后的完整周期部分，保证前端画出干净闭合椭圆
        steady_v = np.round(wave[1, PRE_TRIGGER + 200::4], 4).tolist()
        steady_i = np.round(wave[0, PRE_TRIGGER + 200::4], 4).tolist()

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
                "current": curr_ds,
                "reconstructed_voltage": volt_ds
            },
            "vi_trajectory": [[v, i] for v, i in zip(steady_v, steady_i)]
        }

    with open(os.path.join(output_dir, "web_high_freq_fingerprints.json"), "w", encoding="utf-8") as f:
        json.dump(fingerprints, f, ensure_ascii=False, indent=2)


def main():
    X_wave, X_scale, y_raw, device_groups = load_whited_flac_data(DATA_DIR)
    unique_cls, counts = np.unique(y_raw, return_counts=True)
    valid_cls = set(unique_cls[counts >= 3])
    mask = np.array([label in valid_cls for label in y_raw])
    X_wave, X_scale, y_raw, device_groups = X_wave[mask], X_scale[mask], y_raw[mask], device_groups[mask]

    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y_raw)
    with open(os.path.join(OUTPUT_DIR, "label_mapping.json"), "w", encoding="utf-8") as f:
        json.dump({int(i): l for i, l in enumerate(label_encoder.classes_)}, f, ensure_ascii=False, indent=4)

    gss1 = GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=42)
    train_idx, temp_idx = next(gss1.split(X_wave, y_encoded, groups=device_groups))
    gss2 = GroupShuffleSplit(n_splits=1, test_size=0.5, random_state=42)
    val_sub, test_sub = next(gss2.split(X_wave[temp_idx], y_encoded[temp_idx], groups=device_groups[temp_idx]))
    val_idx, test_idx = temp_idx[val_sub], temp_idx[test_sub]

    np.savez_compressed(
        os.path.join(OUTPUT_DIR, "whited_dataset_v2.npz"),
        X_train=X_wave[train_idx], X_scale_train=X_scale[train_idx], y_train=y_encoded[train_idx],
        X_val=X_wave[val_idx], X_scale_val=X_scale[val_idx], y_val=y_encoded[val_idx],
        X_test=X_wave[test_idx], X_scale_test=X_scale[test_idx], y_test=y_encoded[test_idx]
    )
    export_web_fingerprints(X_wave, X_scale, y_encoded, label_encoder.classes_, OUTPUT_DIR)
    print("✅ whited_dataset_v2.npz 与前端指纹库更新完成！")


if __name__ == "__main__":
    main()
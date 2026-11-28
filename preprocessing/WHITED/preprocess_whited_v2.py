import os
import json
import numpy as np
import soundfile as sf
from scipy.signal import hilbert
from sklearn.preprocessing import LabelEncoder

DATA_DIR = "./DATEN"
OUTPUT_DIR = "./whited_processed_data"
RAW_LEN = 44100
PRE_TRIGGER = 500      # 通电前保留 500 点（看清起跳沿）
POST_TRIGGER = 2000    # 通电后保留 2000 点（覆盖 >2 个完整 50Hz 交流周期）
RAW_CURRENT_CH = 1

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

    # 【改动 1】严格按“独立物理设备数量 >= 2”过滤类别（确保每个类别都能做未见设备盲测）
    valid_cls = set()
    for cls_name in np.unique(y_raw):
        unique_devs = np.unique(device_groups[y_raw == cls_name])
        if len(unique_devs) >= 2:
            valid_cls.add(cls_name)

    mask = np.array([label in valid_cls for label in y_raw])
    X_wave, X_scale, y_raw, device_groups = X_wave[mask], X_scale[mask], y_raw[mask], device_groups[mask]

    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y_raw)
    with open(os.path.join(OUTPUT_DIR, "label_mapping.json"), "w", encoding="utf-8") as f:
        json.dump({int(i): l for i, l in enumerate(label_encoder.classes_)}, f, ensure_ascii=False, indent=4)

    # 【改动 2】按类别分层的 Device-Hold-Out 切分：
    # 保证每个类别至少有 1 台设备在训练集，至少有 1 台未见设备在验证/测试集，且设备完全不重叠
    rng = np.random.RandomState(42)
    train_devs, val_devs, test_devs = set(), set(), set()

    for cls_name in sorted(valid_cls):
        devs = np.unique(device_groups[y_raw == cls_name]).copy()
        rng.shuffle(devs)
        n_d = len(devs)
        n_tr = max(1, int(round(n_d * 0.7)))
        if n_tr >= n_d:
            n_tr = n_d - 1

        train_devs.update(devs[:n_tr])
        rem = devs[n_tr:]
        if len(rem) == 1:
            if len(test_devs) <= len(val_devs):
                test_devs.update(rem)
            else:
                val_devs.update(rem)
        else:
            mid = max(1, len(rem) // 2)
            val_devs.update(rem[:mid])
            test_devs.update(rem[mid:])

    train_idx = np.array([i for i, d in enumerate(device_groups) if d in train_devs])
    val_idx = np.array([i for i, d in enumerate(device_groups) if d in val_devs])
    test_idx = np.array([i for i, d in enumerate(device_groups) if d in test_devs])

    # 【改动 3】校验训练集、验证集、测试集之间物理设备 0 重叠，并将分组信息存入 .npz
    assert len(train_devs & val_devs) == 0 and len(train_devs & test_devs) == 0 and len(val_devs & test_devs) == 0, "发现设备泄露！"

    np.savez_compressed(
        os.path.join(OUTPUT_DIR, "whited_dataset_v2.npz"),
        X_train=X_wave[train_idx], X_scale_train=X_scale[train_idx], y_train=y_encoded[train_idx], groups_train=device_groups[train_idx],
        X_val=X_wave[val_idx],     X_scale_val=X_scale[val_idx],     y_val=y_encoded[val_idx],     groups_val=device_groups[val_idx],
        X_test=X_wave[test_idx],   X_scale_test=X_scale[test_idx],   y_test=y_encoded[test_idx],   groups_test=device_groups[test_idx]
    )
    export_web_fingerprints(X_wave, X_scale, y_encoded, label_encoder.classes_, OUTPUT_DIR)
    print(f"✅ whited_dataset_v2.npz 更新完成！保留 {len(valid_cls)} 个多设备类别 | "
          f"Train: {len(train_idx)}, Val: {len(val_idx)}, Test: {len(test_idx)} | 物理设备重叠数: 0")


if __name__ == "__main__":
    main()

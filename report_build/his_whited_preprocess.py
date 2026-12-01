import os
import json
import numpy as np
import soundfile as sf
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split

# ==================== 1. 配置路径与参数 ====================
DATA_DIR = r"NILM/data/raw/whited"                   # 对应你截图中存放 .flac 文件的文件夹路径
OUTPUT_DIR = r"NILM/report_build/his_whited" # 预处理输出目录
SEQ_LEN = 44100                         # WHITED 采样率为 44.1 kHz，此处截取 1 秒波形 (44100 个采样点)

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ==================== 2. 加载与解析 FLAC 波形函数 ====================
def load_whited_flac_data(data_dir, seq_len=44100):
    """读取 DATEN 文件夹下的 .flac 高频文件并解析标签"""
    if not os.path.exists(data_dir):
        print(f"❌ 错误：找不到路径 {data_dir}，请确认文件夹是否在当前目录下并命名为 DATEN。")
        return np.array([]), np.array([])
        
    files = [f for f in os.listdir(data_dir) if f.endswith('.flac')]
    print(f"📦 发现共计 {len(files)} 个 FLAC 高频波形文件，开始加载...")
    
    X_list = []
    y_list = []
    
    for file_name in files:
        file_path = os.path.join(data_dir, file_name)
        
        # 解析文件名：WHITED 命名规则为 "电器类型_品牌_型号_时间戳.flac"
        # 例如: AC_Electrolux_r5_MK2_20151031065948.flac -> 标签提取第一部分 "AC" 或前两部分
        parts = file_name.split('_')
        if len(parts) >= 2:
            appliance_label = f"{parts[0]}_{parts[1]}"  # 例如 "AC_Electrolux"
        elif len(parts) == 1:
            appliance_label = parts[0]
        else:
            continue
            
        try:
            # 使用 soundfile 读取 .flac 无损音频格式的高频电信号
            waveform, sr = sf.read(file_path)
            
            # 确保波形是二维的 (samples, channels)
            if waveform.ndim == 1:
                waveform = np.stack([waveform, waveform], axis=-1)
                
            # 转置为 [channels, seq_len] 以适配后续模型输入格式
            waveform = waveform.T 
            
            if waveform.shape[1] >= seq_len:
                feature = waveform[:, :seq_len]  # 截取固定长度
                X_list.append(feature)
                y_list.append(appliance_label)
        except Exception as e:
            print(f"⚠️ 读取文件 {file_name} 失败: {e}")

    return np.array(X_list), np.array(y_list)


# ==================== 3. 主流程控制函数 ====================
def main():
    # Step 1: 加载 FLAC 数据
    X, y = load_whited_flac_data(DATA_DIR, seq_len=SEQ_LEN)
    
    if len(X) == 0:
        print("❌ 错误：未成功加载任何有效样本！")
        return
        
    print(f"✅ 成功加载有效样本数: {X.shape[0]}，特征维度: {X.shape[1:]}")
    
    # Step 2: 标签编码 (String -> Int)
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)
    
    # 保存类别映射表供后续使用
    label_mapping = {int(i): label for i, label in enumerate(label_encoder.classes_)}
    with open(os.path.join(OUTPUT_DIR, "label_mapping.json"), "w", encoding='utf-8') as f:
        json.dump(label_mapping, f, ensure_ascii=False, indent=4)
    print("🏷️ 类别映射表已保存至 label_mapping.json")

    # Step 3: Z-score 标准化
    X_mean = X.mean(axis=-1, keepdims=True)
    X_std = X.std(axis=-1, keepdims=True)
    X_normalized = (X - X_mean) / (X_std + 1e-8)

    # Step 4: 划分数据集 (70% 训练集, 15% 验证集, 15% 测试集)
    X_train, X_temp, y_train, y_temp = train_test_split(
        X_normalized, y_encoded, test_size=0.3, random_state=42, stratify=y_encoded
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.5, random_state=42, stratify=y_temp
    )

    # Step 5: 保存为压缩的 .npz 文件
    npz_save_path = os.path.join(OUTPUT_DIR, "whited_dataset.npz")
    np.savez_compressed(
        npz_save_path,
        X_train=X_train, y_train=y_train,
        X_val=X_val, y_val=y_val,
        X_test=X_test, y_test=y_test
    )

    print(f"🎉 WHITED 预处理完成！压缩包已成功保存至: {npz_save_path}")


if __name__ == "__main__":
    main()

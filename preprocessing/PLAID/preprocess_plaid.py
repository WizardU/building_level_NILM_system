import os
import json
import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split

# ==================== 1. 配置全局路径与参数 ====================
# 修改前：
DATA_DIR = "./data/2017"                 # 波形 CSV 所在的文件夹
META_PATH = "./data/meta_2017.json"      # 元数据 JSON 文件的路径
OUTPUT_DIR = "./processed_data"          # 输出结果保存目录
SEQ_LEN = 3000                            # 截取的波形采样点长度

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ==================== 2. 加载与解析数据函数 ====================
def load_plaid_data(meta_path, data_dir, seq_len=3000):
    """读取 meta.json 并匹配加载对应的 CSV 波形数据"""
    with open(meta_path, 'r', encoding='utf-8') as f:
        meta_data = json.load(f)
    
    X_list = []
    y_list = []
    
    print(f"📦 开始解析元数据，共计 {len(meta_data)} 条记录...")
    
    for item in meta_data:
        # 获取实例 ID (例如 "1075")
        instance_id = item.get('id')
        
        # 修正：从嵌套的 meta -> appliance -> type 中提取设备类型作为标签
        appliance_label = item.get('meta', {}).get('appliance', {}).get('type')
        
        if not instance_id or not appliance_label:
            continue
            
        # 构造对应的 CSV 文件名 (例如 1075.csv)
        csv_filename = f"{instance_id}.csv" 
        csv_path = os.path.join(data_dir, csv_filename)
        
        if not os.path.exists(csv_path):
            continue
            
        try:
            df_wave = pd.read_csv(csv_path)
            if len(df_wave) >= seq_len:
                current = df_wave.iloc[:seq_len, 0].values  # 第0列：电流
                voltage = df_wave.iloc[:seq_len, 1].values  # 第1列：电压
                
                # 拼接为双通道输入 [2, seq_len]
                feature = np.stack([current, voltage], axis=0) 
                
                X_list.append(feature)
                y_list.append(appliance_label)
        except Exception as e:
            print(f"⚠️ 读取文件 {csv_filename} 失败: {e}")

    return np.array(X_list), np.array(y_list)


# ==================== 3. 主流程控制函数 ====================
def main():
    # Step 1: 加载原始数据
    X, y = load_plaid_data(META_PATH, DATA_DIR, seq_len=SEQ_LEN)
    
    if len(X) == 0:
        print("❌ 错误：未成功加载任何有效样本！请检查 data_dir 路径或 CSV 文件命名是否与 ID 对应。")
        return
        
    print(f"✅ 成功加载有效样本数: {X.shape[0]}，特征维度: {X.shape[1:]}")
    
    # Step 2: 标签编码 (String -> Int)
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)
    
    # 保存类别映射表 (Label Mapping) 供后续评估与推理使用
    label_mapping = {int(i): label for i, label in enumerate(label_encoder.classes_)}
    with open(os.path.join(OUTPUT_DIR, "label_mapping.json"), "w", encoding='utf-8') as f:
        json.dump(label_mapping, f, ensure_ascii=False, indent=4)
    print("🏷️  类别映射表已保存至 label_mapping.json")

    # Step 3: 波形数据标准化 (Z-score Normalization)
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

# Step 5: 打包保存为单一的 .npz 格式文件
    npz_save_path = os.path.join(OUTPUT_DIR, "plaid_dataset.npz")
    np.savez_compressed(
        npz_save_path,
        X_train=X_train, y_train=y_train,
        X_val=X_val, y_val=y_val,
        X_test=X_test, y_test=y_test
    )

    print(f"🎉 预处理完成！压缩包已成功保存至: {npz_save_path}")

if __name__ == "__main__":
    main()
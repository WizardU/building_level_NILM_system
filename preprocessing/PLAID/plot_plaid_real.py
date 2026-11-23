import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# 设置画图风格
sns.set_theme(style="whitegrid")
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial']

OUTPUT_DIR = "./processed_data"
NPZ_PATH = os.path.join(OUTPUT_DIR, "plaid_dataset.npz")

# ==================== 1. 加载真实的 .npz 数据 ====================
if not os.path.exists(NPZ_PATH):
    print(f"❌ 找不到数据文件: {NPZ_PATH}，请先运行 preprocess.py 生成预处理文件！")
    exit()

print(f"📦 正在加载真实数据集: {NPZ_PATH} ...")
data = np.load(NPZ_PATH)
X_train = data['X_train']  # 获取训练集特征，形状通常为 [N, 2, 3000]
print(f"✅ 加载成功！训练集特征形状: {X_train.shape}")


# ==================== 2. 绘制 PLAID 高频波形样本图 ====================
def plot_plaid_waveform_sample(X, sample_idx=0):
    plt.figure(figsize=(12, 5), dpi=300)
    
    # 确保索引不越界
    if sample_idx >= len(X):
        sample_idx = 0
        
    # 提取第 sample_idx 个样本的通道 0（电流 Current，通道 1 为电压 Voltage）
    current_wave = X[sample_idx, 0, :] 
    
    plt.plot(current_wave, color='#1f77b4', linewidth=1.5, label='PLAID Current Waveform (30 kHz)')
    
    # 标注中心点位置
    center_idx = len(current_wave) // 2
    plt.axvline(x=center_idx, color='#d62728', linestyle='--', linewidth=1.5, label='Event Center Marker')
    plt.scatter([center_idx], [current_wave[center_idx]], color='#d62728', s=100, zorder=5, label='Appliance Feature Point')

    plt.title(f'PLAID High-Frequency Waveform Sample (Train Index #{sample_idx})', fontsize=14, fontweight='bold', pad=12)
    plt.xlabel('Sampling Points (30 kHz)', fontsize=12)
    plt.ylabel('Normalized Current Amplitude', fontsize=12)
    plt.legend(loc='upper right', frameon=True, fontsize=11)
    plt.tight_layout()
    
    save_path = os.path.join(OUTPUT_DIR, 'plaid_real_waveform_sample.png')
    plt.savefig(save_path)
    plt.close()
    print(f"✅ 已生成真实波形样本图: {save_path}")


# ==================== 3. 绘制真实数据的分布对比图 ====================
def plot_plaid_distribution_comparison(X):
    # 将特征拉平进行统计（由于前面做过归一化，这里展示其标准化后的分布）
    flat_data = X.flatten()

    fig, axes = plt.subplots(1, 2, figsize=(14, 5), dpi=300)

    # 子图 1：整体数值分布
    sns.histplot(flat_data, bins=50, kde=True, color='#9467bd', ax=axes[0], alpha=0.6)
    axes[0].set_title('PLAID Processed Feature Distribution', fontsize=13, fontweight='bold')
    axes[0].set_xlabel('Feature Values', fontsize=11)
    axes[0].set_ylabel('Count', fontsize=11)

    # 子图 2：局部放大或核密度估计对比
    sns.kdeplot(flat_data, color='#2ca02c', ax=axes[1], fill=True, alpha=0.4)
    axes[1].set_title('PLAID Feature Density Distribution (KDE)', fontsize=13, fontweight='bold')
    axes[1].set_xlabel('Feature Values', fontsize=11)
    axes[1].set_ylabel('Density', fontsize=11)

    plt.tight_layout()
    save_path = os.path.join(OUTPUT_DIR, 'plaid_real_distribution_comparison.png')
    plt.savefig(save_path)
    plt.close()
    print(f"✅ 已生成真实分布对比图: {save_path}")


if __name__ == "__main__":
    # 执行绘图
    plot_plaid_waveform_sample(X_train, sample_idx=0)  # 你可以修改 sample_idx 查看不同样本
    plot_plaid_distribution_comparison(X_train)
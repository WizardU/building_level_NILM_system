import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# 设置画图风格
sns.set_theme(style="whitegrid")
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial']

OUTPUT_DIR = "./whited_processed_data"
NPZ_PATH = os.path.join(OUTPUT_DIR, "whited_dataset.npz")

# ==================== 1. 加载真实的 .npz 数据 ====================
if not os.path.exists(NPZ_PATH):
    print(f"❌ 找不到数据文件: {NPZ_PATH}，请先运行 preprocess_whited.py 生成预处理文件！")
    exit()

print(f"📦 正在加载 WHITED 数据集: {NPZ_PATH} ...")
data = np.load(NPZ_PATH)
X_train = data['X_train']  # 获取训练集特征，形状通常为 [N, 2, 44100]
print(f"✅ 加载成功！训练集特征形状: {X_train.shape}")


# ==================== 2. 绘制图表 1：高频波形样本图 ====================
def plot_whited_waveform(X, sample_idx=0):
    plt.figure(figsize=(12, 5), dpi=300)
    
    # 确保索引不越界
    if sample_idx >= len(X):
        sample_idx = 0
        
    # 提取通道 0（电流 Current）
    current_wave = X[sample_idx, 0, :] 
    
    plt.plot(current_wave, color='#1f77b4', linewidth=1.2, label='WHITED Current Waveform (44.1 kHz)')
    
    # 标注中心点/暂态时刻
    center_idx = len(current_wave) // 2
    plt.axvline(x=center_idx, color='#d62728', linestyle='--', linewidth=1.5, label='Transient Center')
    plt.scatter([center_idx], [current_wave[center_idx]], color='#d62728', s=100, zorder=5, label='Event Point')

    plt.title(f'WHITED High-Frequency Waveform Sample (Train Index #{sample_idx})', fontsize=14, fontweight='bold', pad=12)
    plt.xlabel('Sampling Points (44.1 kHz)', fontsize=12)
    plt.ylabel('Normalized Current Amplitude', fontsize=12)
    plt.legend(loc='upper right', frameon=True, fontsize=11)
    plt.tight_layout()
    
    save_path = os.path.join(OUTPUT_DIR, 'whited_waveform_sample.png')
    plt.savefig(save_path)
    plt.close()
    print(f"✅ [图 1/2] 已成功生成波形样本图: {save_path}")


# ==================== 3. 绘制图表 2：特征分布对比图（内部含两个子图） ====================
def plot_whited_distribution(X):
    flat_data = X.flatten()

    # 创建包含左右两个子图的大图
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), dpi=300)

    # 子图 1：直方图 + KDE
    sns.histplot(flat_data, bins=50, kde=True, color='#9467bd', ax=axes[0], alpha=0.6)
    axes[0].set_title('WHITED Processed Feature Distribution', fontsize=13, fontweight='bold')
    axes[0].set_xlabel('Feature Values', fontsize=11)
    axes[0].set_ylabel('Count', fontsize=11)

    # 子图 2：KDE 密度分布图
    sns.kdeplot(flat_data, color='#2ca02c', ax=axes[1], fill=True, alpha=0.4)
    axes[1].set_title('WHITED Feature Density Distribution (KDE)', fontsize=13, fontweight='bold')
    axes[1].set_xlabel('Feature Values', fontsize=11)
    axes[1].set_ylabel('Density', fontsize=11)

    plt.tight_layout()
    save_path = os.path.join(OUTPUT_DIR, 'whited_distribution_comparison.png')
    plt.savefig(save_path)
    plt.close()
    print(f"✅ [图 2/2] 已成功生成分布对比图: {save_path}")


if __name__ == "__main__":
    print("🚀 开始执行绘图任务...")
    plot_whited_waveform(X_train, sample_idx=0)
    plot_whited_distribution(X_train)
    print("🎉 所有图表绘制完毕，请到 whited_processed_data/ 目录下查看！")
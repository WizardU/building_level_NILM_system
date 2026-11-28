import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

# 设置绘图风格 (适合学术/技术 PPT)
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial']  # 确保兼容性
plt.rcParams['axes.unicode_minus'] = False

# ==========================================
# 图 1：预处理前后完整/局部时域对比 (Time-Series Comparison)
# ==========================================
def plot_timeseries_comparison(raw_series, clean_series, sample_range=(0, 2000)):
    fig, axes = plt.subplots(2, 1, figsize=(12, 6), sharex=True, dpi=300)
    
    start, end = sample_range
    
    # 原始数据
    axes[0].plot(raw_series.iloc[start:end].values, color='#e74c3c', alpha=0.8, linewidth=1, label='Raw Mains (Irregular & Noisy)')
    axes[0].set_title('Before Preprocessing: Raw Signal with Missing/Irregular Sampling & Outliers', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Power (W)', fontsize=10)
    axes[0].legend(loc='upper right')
    axes[0].grid(True, linestyle='--', alpha=0.5)
    
    # 清洗及重采样后数据
    axes[1].plot(clean_series[start:end], color='#2ecc71', linewidth=1.2, label='Preprocessed Mains (6s Resampled & Cleaned)')
    axes[1].set_title('After Preprocessing: Resampled (6s), Clipped & Aligned Time-Series', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('Sample Index (6s intervals)', fontsize=10)
    axes[1].set_ylabel('Power (W)', fontsize=10)
    axes[1].legend(loc='upper right')
    axes[1].grid(True, linestyle='--', alpha=0.5)
    
    plt.tight_layout()
    plt.savefig('1_timeseries_comparison.png', bbox_inches='tight')
    print("已保存：1_timeseries_comparison.png")
    plt.close()

# ==========================================
# 图 2：Seq2Point 滑动窗口与预测目标示意图 (Sliding Window & Target)
# ==========================================
def plot_seq2point_sample(X, Y, sample_idx=500, window_size=599):
    plt.figure(figsize=(10, 4.5), dpi=300)
    
    window = X[sample_idx]
    target = Y[sample_idx]
    mid_idx = window_size // 2
    
    # 绘制输入窗口序列
    plt.plot(range(window_size), window, color='#3498db', linewidth=1.5, label=f'Mains Input Window (Length = {window_size})')
    
    # 高亮标注预测中心点
    plt.axvline(x=mid_idx, color='#e74c3c', linestyle='--', alpha=0.7, label='Center Point Marker')
    plt.scatter([mid_idx], [target], color='#e74c3c', s=100, zorder=5, label=f'Target (Fridge Power = {target:.1f}W)')
    
    plt.title(f'Seq2Point Model Input Sample (Window Index #{sample_idx})', fontsize=12, fontweight='bold')
    plt.xlabel('Window Relative Time Steps (0 to 598)', fontsize=10)
    plt.ylabel('Mains Power (W)', fontsize=10)
    plt.legend(loc='upper right', frameon=True)
    plt.grid(True, linestyle='--', alpha=0.5)
    
    plt.tight_layout()
    plt.savefig('2_seq2point_window_sample.png', bbox_inches='tight')
    print("已保存：2_seq2point_window_sample.png")
    plt.close()

# ==========================================
# 图 3：数据归一化前后分布对比 (Distribution Check)
# ==========================================
def plot_distribution_comparison(X_raw, X_normalized):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), dpi=300)
    
    # 原始值分布
    sns.histplot(X_raw.flatten()[:50000], bins=50, ax=axes[0], color='#9b59b6', kde=True)
    axes[0].set_title('Raw Power Distribution (Watts)', fontsize=11, fontweight='bold')
    axes[0].set_xlabel('Power (W)', fontsize=10)
    axes[0].set_ylabel('Count', fontsize=10)
    
    # Standardized 归一化后分布
    sns.histplot(X_normalized.flatten()[:50000], bins=50, ax=axes[1], color='#1abc9c', kde=True)
    axes[1].set_title('Standardized Feature Distribution (Z-Score)', fontsize=11, fontweight='bold')
    axes[1].set_xlabel('Standardized Values (Mean=0, Std=1)', fontsize=10)
    axes[1].set_ylabel('Count', fontsize=10)
    
    plt.tight_layout()
    plt.savefig('3_distribution_comparison.png', bbox_inches='tight')
    print("已保存：3_distribution_comparison.png")
    plt.close()

# ==========================================
# 主运行程序：加载已生成的 npz 进行可视化
# ==========================================
if __name__ == '__main__':
    print("正在读取 redd_processed.npz...")
    data = np.load('redd_processed.npz')
    X = data['X']  # (N, 599)
    Y = data['Y']  # (N,)
    
    # 1. 生成 Seq2Point 单个滑动窗口与目标点的可视化
    plot_seq2point_sample(X, Y, sample_idx=1000, window_size=599)
    
    # 2. 生成归一化前后对比图
    X_mean = X.mean()
    X_std = X.std() + 1e-8
    X_norm = (X - X_mean) / X_std
    plot_distribution_comparison(X, X_norm)
    
    # 3. 提示
    print("\n对比图已全部成功导出！图片文件列表：")
    print(" 1. 2_seq2point_window_sample.png (显示滑动窗口与中心预测点，精美入PPT)")
    print(" 2. 3_distribution_comparison.png (显示归一化前后数据分布差异)")
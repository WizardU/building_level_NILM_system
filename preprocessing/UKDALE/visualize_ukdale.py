import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial']
plt.rcParams['axes.unicode_minus'] = False

# ==========================================
# 1. 绘制 Seq2Point 滑动窗口与目标 (直接随机抽取 1 个 Window，毫秒级)
# ==========================================
def plot_seq2point_sample(X, Y, sample_idx=5000, window_size=599):
    plt.figure(figsize=(10, 4.5), dpi=300)
    
    # 只提取单条样本 (1, 599)，不占用内存
    window = X[sample_idx]
    target = Y[sample_idx]
    mid_idx = window_size // 2
    
    plt.plot(range(window_size), window, color='#2980b9', linewidth=1.5, label=f'UK-DALE Mains Window (Length = {window_size})')
    plt.axvline(x=mid_idx, color='#e74c3c', linestyle='--', alpha=0.7, label='Center Prediction Marker')
    plt.scatter([mid_idx], [target], color='#e74c3c', s=100, zorder=5, label=f'Target (Fridge Power = {target:.1f}W)')
    
    plt.title(f'UK-DALE Seq2Point Input Sample (Window Index #{sample_idx})', fontsize=12, fontweight='bold')
    plt.xlabel('Window Relative Time Steps (0 to 598, 6s per step)', fontsize=10)
    plt.ylabel('Mains Active Power (W)', fontsize=10)
    plt.legend(loc='upper right', frameon=True)
    plt.grid(True, linestyle='--', alpha=0.5)
    
    plt.tight_layout()
    plt.savefig('ukdale_1_seq2point_window.png', bbox_inches='tight')
    print("已成功保存：ukdale_1_seq2point_window.png")
    plt.close()

# ==========================================
# 2. 绘制数据分布图 (采用 50,000 点随机抽样，兼顾统计特性与画图速度)
# ==========================================
def plot_distribution_comparison(X_raw, X_normalized, sample_count=50000):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), dpi=300)
    
    # 【关键优化】：随机均匀采样 50,000 个数值绘制直方图，避免全量 1132 万点挤爆内存
    rng = np.random.default_rng(seed=42)
    sample_indices = rng.choice(X_raw.shape[0], size=min(sample_count, X_raw.shape[0]), replace=False)
    
    raw_samples = X_raw[sample_indices, :].flatten()
    norm_samples = X_normalized[sample_indices, :].flatten()
    
    # 原始分布
    sns.histplot(raw_samples, bins=50, ax=axes[0], color='#8e44ad', kde=True)
    axes[0].set_title('UK-DALE Raw Power Distribution (Watts)', fontsize=11, fontweight='bold')
    axes[0].set_xlabel('Power (W)', fontsize=10)
    axes[0].set_ylabel('Count', fontsize=10)
    
    # 标准化后分布
    sns.histplot(norm_samples, bins=50, ax=axes[1], color='#16a085', kde=True)
    axes[1].set_title('UK-DALE Standardized Feature Distribution (Z-Score)', fontsize=11, fontweight='bold')
    axes[1].set_xlabel('Standardized Values (Mean=0, Std=1)', fontsize=10)
    axes[1].set_ylabel('Count', fontsize=10)
    
    plt.tight_layout()
    plt.savefig('ukdale_2_distribution_comparison.png', bbox_inches='tight')
    print("已成功保存：ukdale_2_distribution_comparison.png")
    plt.close()

# ==========================================
# 主流程
# ==========================================
if __name__ == '__main__':
    npz_file = 'ukdale_building1_fridge.npz'
    print(f"正在读取 {npz_file} (内存映射模式，不占用内存)...")
    
    # 【核心技巧】：使用 mmap_mode='r' 打开，只读取索引不一次性加载所有数据到内存
    data = np.load(npz_file, mmap_mode='r')
    X = data['X']
    Y = data['Y']
    
    print("正在生成 Seq2Point 样本示意图...")
    plot_seq2point_sample(X, Y, sample_idx=10000, window_size=599)
    
    print("正在计算均值与方差...")
    # 随机采样计算均值与标准差
    sample_sub = X[:100000]
    X_mean = sample_sub.mean()
    X_std = sample_sub.std() + 1e-8
    
    print("正在生成分布对比图...")
    # 只传递需要计算的局部数据，不复制整个几 GB 的数组
    plot_distribution_comparison(sample_sub, (sample_sub - X_mean) / X_std)
    
    print("\n所有 UK-DALE 可视化图表已在瞬间导出完成！")
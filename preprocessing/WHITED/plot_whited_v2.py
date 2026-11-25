import os
import json
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial']

OUTPUT_DIR = "./whited_processed_data"
PRE_TRIGGER = 500

data = np.load(os.path.join(OUTPUT_DIR, "whited_dataset_v2.npz"))
X_train, X_scale_train, y_train = data['X_train'], data['X_scale_train'], data['y_train']
with open(os.path.join(OUTPUT_DIR, "label_mapping.json"), "r", encoding="utf-8") as f:
    label_map = {int(k): v for k, v in json.load(f).items()}


def plot_transient_and_clean_vi(X, y, sample_idx=0):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5), dpi=300)
    curr, volt = X[sample_idx, 0, :], X[sample_idx, 1, :]
    cls_name = label_map.get(int(y[sample_idx]), f"Class_{y[sample_idx]}")

    axes[0].plot(curr, color='#2ca02c', linewidth=1.4, label='Normalized Current (I)')
    axes[0].plot(volt, color='#ff7f0e', linewidth=1.2, linestyle='--', label='Hilbert Reconstructed Voltage (V)')
    axes[0].axvline(x=PRE_TRIGGER, color='#d62728', linestyle=':', linewidth=1.5, label='Switch-On Trigger (t=0)')
    axes[0].set_title(f'Sliced Switching Transient ({cls_name}, Sample #{sample_idx})', fontsize=12, fontweight='bold')
    axes[0].set_xlabel('Local Sampling Points (44.1 kHz)', fontsize=11)
    axes[0].set_ylabel('Z-Score Normalized Amplitude', fontsize=11)
    axes[0].legend(loc='upper right', frameon=True)

    # 跳过通电前零电流和最初 250 点的电感火花，截取完整的 2 个稳态周期画闭合椭圆
    v_clean = volt[PRE_TRIGGER + 250:]
    i_clean = curr[PRE_TRIGGER + 250:]
    axes[1].plot(v_clean, i_clean, color='#7570b3', linewidth=1.4, alpha=0.9, label='Steady V-I Trajectory (Closed)')
    axes[1].scatter(v_clean[0], i_clean[0], color='#e7298a', s=65, zorder=5, label='Cycle Start')
    axes[1].set_title(f'Closed V-I Phase Trajectory ({cls_name})', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('Reconstructed Voltage (V)', fontsize=11)
    axes[1].set_ylabel('Normalized Current (I)', fontsize=11)
    axes[1].axis('equal')
    axes[1].legend(loc='upper right', frameon=True)

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'whited_v2_transient_and_vi.png'))
    plt.close()


def plot_confusion_pair_analysis(X, X_scale, y):
    inv_map = {v.lower(): k for k, v in label_map.items()}
    chosen_pair = None
    for cls_a, cls_b in [("Kettle", "CoffeeMachine"), ("Kettle", "Iron"), ("GameConsole", "Laptop")]:
        ma = [k for n, k in inv_map.items() if cls_a.lower() in n]
        mb = [k for n, k in inv_map.items() if cls_b.lower() in n]
        if ma and mb:
            chosen_pair = (ma[0], mb[0])
            break
    if chosen_pair is None:
        ids = sorted(list(label_map.keys()))
        chosen_pair = (ids[0], ids[1])

    id_a, id_b = chosen_pair
    name_a, name_b = label_map[id_a], label_map[id_b]
    idx_a, idx_b = np.where(y == id_a)[0], np.where(y == id_b)[0]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5), dpi=300)
    start_vi = PRE_TRIGGER + 250
    axes[0].plot(X[idx_a[0], 1, start_vi:], X[idx_a[0], 0, start_vi:],
                 color='#1f77b4', linewidth=1.6, alpha=0.85, label=f'{name_a} (Normalized V-I)')
    axes[0].plot(X[idx_b[0], 1, start_vi:], X[idx_b[0], 0, start_vi:],
                 color='#d62728', linewidth=1.6, linestyle='--', alpha=0.85, label=f'{name_b} (Normalized V-I)')
    axes[0].set_title(f'Why Confusion Happens: Overlapping Normalized V-I\n({name_a} vs. {name_b})', fontsize=11.5, fontweight='bold')
    axes[0].set_xlabel('Reconstructed Voltage (V)', fontsize=11)
    axes[0].set_ylabel('Normalized Current (I)', fontsize=11)
    axes[0].axis('equal')
    axes[0].legend(loc='upper right', frameon=True)

    feat_names = ['Peak Current', 'RMS Current', 'Crest Factor', 'Inrush Ratio']
    means_a, means_b = np.mean(X_scale[idx_a], axis=0), np.mean(X_scale[idx_b], axis=0)
    x_pos = np.arange(len(feat_names))
    width = 0.35
    b1 = axes[1].bar(x_pos - width / 2, means_a, width, label=name_a, color='#1f77b4', alpha=0.88)
    b2 = axes[1].bar(x_pos + width / 2, means_b, width, label=name_b, color='#d62728', alpha=0.88)
    axes[1].set_title(f'How X_scale Resolves It: Pre-Norm Physical Metrics\n({name_a} vs. {name_b})', fontsize=11.5, fontweight='bold')
    axes[1].set_xticks(x_pos)
    axes[1].set_xticklabels(feat_names, fontsize=10.5)
    axes[1].set_ylabel('Physical Feature Value (Mean)', fontsize=11)
    axes[1].legend(loc='upper right', frameon=True)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        axes[1].annotate(f'{h:.2f}', xy=(bar.get_x() + bar.get_width() / 2, h),
                         xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=8.5)

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'whited_v2_confusion_resolved.png'))
    plt.close()


def plot_norm_distribution(X):
    flat_curr = X[:, 0, PRE_TRIGGER:].flatten()  # 统计通电后的有效波形分布
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), dpi=300)

    sns.histplot(flat_curr, bins=80, kde=True, color='#9467bd', ax=axes[0], alpha=0.6)
    axes[0].set_xlim(-3.5, 3.5)
    axes[0].set_title('Normalized Current Histogram & KDE', fontsize=12, fontweight='bold')
    axes[0].set_xlabel('Z-Score Value', fontsize=11)

    sns.kdeplot(flat_curr, color='#2ca02c', ax=axes[1], fill=True, alpha=0.4)
    axes[1].set_xlim(-3.5, 3.5)
    axes[1].set_title('Feature Density Distribution (Zero-Mean Verification)', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('Z-Score Value', fontsize=11)

    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'whited_v2_norm_distribution.png'))
    plt.close()


if __name__ == "__main__":
    plot_transient_and_clean_vi(X_train, y_train, sample_idx=0)
    plot_confusion_pair_analysis(X_train, X_scale_train, y_train)
    plot_norm_distribution(X_train)
    print("🎉 精修版 3 张图表生成完毕！")
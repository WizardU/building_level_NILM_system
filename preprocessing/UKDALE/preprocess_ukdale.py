import numpy as np
import pandas as pd

# ==========================================
# 1. 读取 UK-DALE 数据 (支持 .h5 格式)
# ==========================================
def load_ukdale_series(h5_path, building='building1', meter='meter1'):
    key = f'/{building}/elec/{meter}'
    print(f"正在读取 {key}...")
    
    # 使用 pandas 读取 PyTables HDF5 节点
    df = pd.read_hdf(h5_path, key=key)
    
    if isinstance(df, pd.DataFrame):
        power_col = df.columns[0]
        series = df[power_col]
    else:
        series = df
        
    # 确保时间戳升序排列
    series.index = pd.to_datetime(series.index, unit='s' if series.index.dtype != 'datetime64[ns]' else None)
    series = series.sort_index()
    return series

# ==========================================
# 2. 6秒重采样、离群值截断与时间轴对齐
# ==========================================
def preprocess_mains_and_appliance(mains_series, app_series, sample_period='6s', max_power=10000):
    print("正在进行截断与 6 秒重采样...")
    # 裁剪负数与极高异常噪声
    mains_series = mains_series.clip(lower=0, upper=max_power)
    app_series = app_series.clip(lower=0, upper=max_power)
    
    # 统一降采样为 6s，缺省值前后填充
    mains_resampled = mains_series.resample(sample_period).mean().ffill().bfill()
    app_resampled = app_series.resample(sample_period).mean().ffill().bfill()
    
    # 时间轴内连接对齐
    df = pd.concat([mains_resampled, app_resampled], axis=1, keys=['mains', 'appliance']).dropna()
    return df['mains'].values, df['appliance'].values

# ==========================================
# 3. Seq2Point 滑动窗口构建 (599 窗口)
# ==========================================
def create_sliding_windows(mains, appliance, window_size=599, stride=1):
    print("正在构建 Seq2Point 滑动窗口...")
    assert window_size % 2 != 0, "Window size 必须为奇数"
    half_w = window_size // 2
    
    X, Y = [], []
    # 遍历生成 (N, 599) 矩形张量与中心回归目标
    for i in range(half_w, len(mains) - half_w, stride):
        X.append(mains[i - half_w : i + half_w + 1])
        Y.append(appliance[i])
        
    return np.array(X, dtype=np.float32), np.array(Y, dtype=np.float32)

# ==========================================
# 主流程
# ==========================================
if __name__ == '__main__':
    # 填入你下载的 ukdale 文件路径
    h5_file = 'ukdale.h5' 
    
    # 提取 Building 1 的总线 (Meter 1) 与 目标电器 (如 Meter 6 冰箱)
    mains_s = load_ukdale_series(h5_file, building='building1', meter='meter1')
    fridge_s = load_ukdale_series(h5_file, building='building1', meter='meter6') 
    
    # 预处理清洗与重采样
    mains_clean, fridge_clean = preprocess_mains_and_appliance(mains_s, fridge_s, sample_period='6s')
    
    # 生成 Seq2Point 数据切片 (如需要减小体积传微信，可将 stride 设为 2 或 3)
    X, Y = create_sliding_windows(mains_clean, fridge_clean, window_size=599, stride=1)
    
    print(f"预处理完成！特征 X 形状: {X.shape}, 目标 Y 形状: {Y.shape}")
    
    # 保存处理好的数据集
    output_filename = 'ukdale_building1_fridge.npz'
    np.savez(output_filename, X=X, Y=Y)
    print(f"数据已成功导出至: {output_filename}")
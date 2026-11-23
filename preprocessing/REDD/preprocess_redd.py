import numpy as np
import pandas as pd

# ==========================================
# 1. 使用 pandas 读取 redd.h5 时间序列
# ==========================================
def load_redd_series(h5_path, building='building1', meter='meter1'):
    # HDF5 内部节点路径通常为 /building1/elec/meter1
    key = f'/{building}/elec/{meter}'
    
    # pandas.read_hdf 底层使用 PyTables，能自动处理 Blosc/Zlib 压缩
    df = pd.read_hdf(h5_path, key=key)
    
    # 提取功率列 (通常为 'values_block_0' 或 'power')
    if isinstance(df, pd.DataFrame):
        power_col = df.columns[0]
        series = df[power_col]
    else:
        series = df
        
    # 如果索引是时间戳格式，确保排序
    series.index = pd.to_datetime(series.index, unit='s' if series.index.dtype != 'datetime64[ns]' else None)
    series = series.sort_index()
    return series

# ==========================================
# 2. 清洗、重采样与时间轴对齐
# ==========================================
def preprocess_mains_and_appliance(mains_series, app_series, sample_period='6s', max_power=10000):
    mains_series = mains_series.clip(lower=0, upper=max_power)
    app_series = app_series.clip(lower=0, upper=max_power)
    
    # 6 秒重采样并前后填充缺失值
    mains_resampled = mains_series.resample(sample_period).mean().ffill().bfill()
    app_resampled = app_series.resample(sample_period).mean().ffill().bfill()
    
    # 对齐时间轴
    df = pd.concat([mains_resampled, app_resampled], axis=1, keys=['mains', 'appliance']).dropna()
    return df['mains'].values, df['appliance'].values

# ==========================================
# 3. 滑动窗口切片 (Seq2Point)
# ==========================================
def create_sliding_windows(mains, appliance, window_size=599, stride=1):
    assert window_size % 2 != 0, "Window size 必须为奇数"
    half_w = window_size // 2
    
    X, Y = [], []
    for i in range(half_w, len(mains) - half_w, stride):
        X.append(mains[i - half_w : i + half_w + 1])
        Y.append(appliance[i])
        
    return np.array(X, dtype=np.float32), np.array(Y, dtype=np.float32)

# ==========================================
# 执行入口
# ==========================================
if __name__ == '__main__':
    h5_file = 'redd.h5'
    
    print("正在从 redd.h5 读取数据...")
    # meter1 通常为总线 (mains)，meter5 为冰箱 (fridge)
    mains_s = load_redd_series(h5_file, building='building1', meter='meter1')
    fridge_s = load_redd_series(h5_file, building='building1', meter='meter5') 
    
    print("正在重采样与清洗数据...")
    mains_clean, fridge_clean = preprocess_mains_and_appliance(mains_s, fridge_s, sample_period='6s')
    
    print("正在进行滑动窗口切片...")
    X, Y = create_sliding_windows(mains_clean, fridge_clean, window_size=599, stride=1)
    
    print(f"切片完成！输入张量 X 形状: {X.shape}, 标签张量 Y 形状: {Y.shape}")
    
    np.savez('redd_processed.npz', X=X, Y=Y)
    print("已成功保存至 redd_processed.npz！")
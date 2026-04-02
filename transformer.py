import pandas as pd
import numpy as np
import os
import re

def time_convert(value):
    try:
        if isinstance(value, str) and ':' in value:
            m1 = int(value[0])
            s1 = float(value[2:])
            return m1 * 60 + s1
        return None
    except (ValueError, IndexError):
        return None
    
allowance_map = {
    '☆': 3,  # Giảm 3kg - apprentice mới nhất
    '△': 2,  # Giảm 2kg
    '▲': 1,  # Giảm 1kg
}

def jockey_weight_convert(value):
    if pd.isna(value) or str(value) == "":
        return np.nan, 0.0, np.nan

    # Tách tên jockey và phần cân nặng
    parts = value.rsplit(' - ', 1)
    jockey = parts[0].strip()
    weight_raw = parts[1].strip() if len(parts) > 1 else value

    # Tìm ký hiệu allowance trong weight_raw
    allowance = 0.0
    for symbol, kg in allowance_map.items():
        if symbol in weight_raw:
            allowance = kg
            weight_raw = weight_raw.replace(symbol, '').strip()
            break

    return jockey, allowance, float(weight_raw)

margin_map = {
    'NS':  0.1,   # Nose
    'HD':  0.2,   # Head  
    'NK':  0.3,   # Neck
    '1/2': 0.5,
    '3/4': 0.75,
    '1':   1.0,
    '1 1/4': 1.25,
    '1 1/2': 1.5,
    '1 3/4': 1.75,
    '2':   2.0,
    '2 1/2': 2.5,
    '3':   3.0,
    '3 1/2': 3.5,
    '4':   4.0,
    '5':   5.0,
    '6':   6.0,
    '7':   7.0,
    '8':   8.0,
    '9':   9.0,
    '10':  10.0,
    'DS':  20.0,  # Distanced — quy ước >10 lengths
}

for year in range(len(os.listdir("raw_html"))):
    df = pd.read_csv(f"processed_data/stakes_202{6-year}.csv", encoding='utf-8-sig')
    df_detail = pd.read_csv(f"processed_data/details_202{6-year}.csv", encoding='utf-8-sig')

    print(f"Đọc được {len(df)} bản ghi thô từ stakes_202{6-year}.csv")

    # Chuẩn hóa thời gian (1:20 -> 80s...)
    df['Time'] = df['Time'].map(time_convert)

    # Tách cột giới tính và tuổi
    df['Sex'] = df['Sex Age'].str.split('.').str[0]
    df['Age'] = df['Sex Age'].str.split('.').str[1]
    df = df.drop(columns=['Sex Age'])
    dam_idx = df.columns.get_loc('Dam')
    df.insert(dam_idx + 1, 'Sex', df.pop('Sex'))
    df.insert(dam_idx + 2, 'Age', df.pop('Age'))

    # Ghép bảng stakes và stakes detail
    df_final = pd.merge(df, df_detail, on='Race Link', how='left')

    # Loại bỏ loại sân "JUMP"
    df_final = df_final[df_final['Surface'] != 'JUMP']

    if 'Race Name_y' in df_final.columns:
        df_final = df_final.drop(columns=['Race Name_y'])
        df_final = df_final.rename(columns={'Race Name_x': 'Race Name'})

    if 'Year_y' in df_final.columns:
        df_final = df_final.drop(columns=['Year_y'])
        df_final = df_final.rename(columns={'Year_x': 'Year'})

    # Tách cột Jockey Weight làm 3 cột
    df_final[['Jockey', 'Weight Allowance', 'Jockey Weight']] = df['Jockey Weight'].apply(
    lambda x: pd.Series(jockey_weight_convert(x))
    )

    # Lấy dữ liệu Horse Weight và Weight Change
    df_final['Weight Change'] = df_final['Horse Weight'].str.extract(r'\(([+-]?\d+)\)').astype(float)
    df_final['Horse Weight'] = df_final['Horse Weight'].str.extract(r'(\d+)').astype(float)
    df_final['Weight Change'] = df_final['Weight Change'].fillna(0)
    df_final['Weight Allowance'] = df_final['Weight Allowance'].fillna(0)

    # Tách cột Trainer và Trainer Location
    df_final['Trainer'] = df_final['Trainer (Location)'].str.rsplit(' - ', n=1).str[0].str.strip()
    df_final['Trainer Location'] = df_final['Trainer (Location)'].str.extract(r'\((\w+)\)')
    df_final = df_final.drop(columns=['Trainer (Location)'])

    # Tách cột Owner và Breeding Farm
    df_final['Owner'] = df_final['Owner Breeding Farm'].str.rsplit(' - ', n=1).str[0].str.strip()
    df_final['Breeding Farm'] = df_final['Owner Breeding Farm'].str.rsplit(' - ', n=1).str[1].str.strip()
    mask = df_final['Breeding Farm'].isna()
    df_final.loc[mask, 'Breeding Farm'] = df_final.loc[mask, 'Owner']
    df_final.loc[mask, 'Owner'] = 'UNKNOWN'
    df_final['Owner'] = df_final['Owner'].fillna('UNKNOWN')
    df_final['Breeding Farm'] = df_final['Breeding Farm'].fillna('UNKNOWN')
    df_final = df_final.drop(columns=['Owner Breeding Farm'])

    # Đổi dữ liệu cột FP sang số
    df_final['FP'] = pd.to_numeric(df_final['FP'], errors='coerce')  # '**' và chữ → NaN

    # Map dữ liệu cột Margin (1/2 -> 0.5...)
    df_final['Margin'] = df_final['Margin'].astype(str).str.strip()
    df_final['Margin'] = df_final['Margin'].map(margin_map)
    df_final['Margin'] = df_final['Margin'].fillna(0.0)

    # Map dữ liệu cột Weight Allowance
    df_final['Weight Allowance'] = df_final['Weight Allowance'].astype(str).str.strip()
    
    # Bỏ chữ M trong cột Distance (2000M -> 2000...), đổi dữ liệu cột Date (YYYY/MM/DD)
    df_final['Distance'] = df_final['Distance'].str.replace('M', '').astype(int)
    df_final['Date'] = pd.to_datetime(df_final['Date'], format='%b %d %Y')

    # Đổi giới tính Colt, Filly -> Horse, Mare
    df_final['Sex'] = df_final['Sex'].replace({'Colt': 'Horse', 'Filly': 'Mare'})

    df_final['Conditions'] = df_final['Conditions'].fillna('UNKNOWN')

    # Loại bỏ cột không có giá trị FP, Time, PaEC
    df_final = df_final.dropna(subset=['FP', 'Time', 'Position at Each Corner'])

    # Điền khuyết bằng median
    df_final['Time'] = df_final.groupby('Race Link')['Time'].transform(lambda x: x.fillna(x.median()))
    df_final['L3F'] = df_final.groupby(['Distance', 'Surface'])['L3F'].transform(lambda x: x.fillna(x.median()))
    df_final['WR'] = df_final.groupby('Race Link')['WR'].transform(lambda x: x.fillna(x.median()))
    df_final['Horse Weight'] = df_final['Horse Weight'].fillna(df_final['Horse Weight'].median())
    df_final['Jockey Weight'] = df_final['Jockey Weight'].fillna(df_final['Jockey Weight'].median())

    # Điền khuyết các cột thông tin chữ
    string_cols = ['Jockey', 'Trainer Location', 'Breeding Farm']
    for col in string_cols:
        if col in df_final.columns:
            df_final[col] = df_final[col].fillna('UNKNOWN')

    os.makedirs("clean_data", exist_ok=True)
    df_final.to_csv(f"clean_data/races202{6-year}_clean.csv", index=False, encoding="utf-8-sig")
    print(f"✅ Đã lưu clean_data/races202{6-year}_clean.csv ({len(df)} bản ghi)")

    print(df.head())
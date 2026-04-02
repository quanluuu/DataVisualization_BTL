import pandas as pd

df23 = pd.read_csv('clean_data/races2023_clean.csv')
df24 = pd.read_csv('clean_data/races2024_clean.csv')
df25 = pd.read_csv('clean_data/races2025_clean.csv')
df26 = pd.read_csv('clean_data/races2026_clean.csv')

df = pd.concat([df23, df24, df25, df26], ignore_index=True)
df.to_csv('clean_data/races2023_2026.csv', index=False, encoding='utf-8-sig')
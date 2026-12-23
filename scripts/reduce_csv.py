"""
Скрипт для уменьшения размера CSV файла вакансий.
Оставляет аналитические данные и навыки (Keys), убирает только огромные описания.
"""
import pandas as pd
from pathlib import Path

# Пути
project_root = Path(__file__).parent.parent
input_file = project_root / 'data' / 'IT_vacancies_full.csv'
output_file = project_root / 'data' / 'IT_vacancies_reduced.csv'

print(f"Загружаем {input_file}...")
df = pd.read_csv(input_file, encoding='utf-8')

print(f"\n📊 Исходный размер: {input_file.stat().st_size / (1024*1024):.2f} MB")
print(f"📊 Строк: {len(df)}, Колонок: {len(df.columns)}")

# === Оставляем нужные колонки (вернули Keys!) ===
columns_to_keep = [
    'Ids',              # ID вакансии
    'Name',             # Название вакансии
    'From',             # Зарплата от
    'To',               # Зарплата до
    'Experience',       # Требуемый опыт
    'Schedule',         # График работы
    'Keys',             # 🌟 Навыки (ключевые слова)
    'Area',             # Город/регион
    'Professional roles',  # Профессиональная роль
    'Specializations',  # Специализации
    'Profarea names',   # Область профессии
    'Published at'      # Дата публикации
]

# Проверяем, что все колонки существуют
existing_columns = [col for col in columns_to_keep if col in df.columns]
print(f"\n✅ Оставляем {len(existing_columns)} колонок из {len(df.columns)}")

df_reduced = df[existing_columns].copy()

# Фильтруем: оставляем только IT-вакансии (по Profarea names)
it_mask = df_reduced['Profarea names'].str.contains('Информационные технологии', na=False)
df_it = df_reduced[it_mask].copy()

print(f"\n📊 IT-вакансий найдено: {len(df_it)} из {len(df_reduced)}")

# Берём случайную выборку, чтобы файл был лёгким (например, 10000 строк)
if len(df_it) > 10000:
    df_it = df_it.sample(n=10000, random_state=42)
    print(f"📊 Взята случайная выборка: 10000 строк")

# Сохраняем
df_it.to_csv(output_file, index=False, encoding='utf-8')

print(f"\n✅ Сохранено в {output_file}")
print(f"📊 Новый размер: {len(df_it)} строк, {len(df_it.columns)} колонок")
print(f"📊 Размер файла: {output_file.stat().st_size / (1024*1024):.2f} MB")
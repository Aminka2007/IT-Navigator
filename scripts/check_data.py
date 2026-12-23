import ast
import pandas as pd
from pathlib import Path

# 1. Находим корень проекта (поднимаемся на 1 уровень выше папки scripts)
BASE_DIR = Path(__file__).resolve().parent.parent
# 2. Формируем абсолютный путь к файлу
DATA_PATH = BASE_DIR / "data" / "IT_vacancies_reduced.csv"

COLUMNS = ["vacancy_id", "title", "salary_from", "salary_to", "experience",
           "employment", "skills", "city", "roles", "categories",
           "industry", "published_at"]

def parse_list(v):
    if pd.isna(v) or str(v).strip() == "":
        return []
    try:
        r = ast.literal_eval(v)
        return r if isinstance(r, list) else []
    except (ValueError, SyntaxError):
        return []

# 3. Читаем файл по абсолютному пути
df = pd.read_csv(DATA_PATH, header=None, names=COLUMNS)

print(f"✅ Успешно загружено строк: {len(df)}")
print(f"Дубликатов id: {df.vacancy_id.duplicated().sum()}")
print("\n📊 Пропуски по колонкам:")
print(df.isna().sum())

df["skills"] = df["skills"].apply(parse_list)
df["roles"] = df["roles"].apply(parse_list)
print(f"\n🛠 Пустые списки навыков: {(df.skills.str.len() == 0).sum()}")
print(f"💰 Вакансий с указанной зарплатой: {df.salary_from.notna().sum()} / {len(df)}")
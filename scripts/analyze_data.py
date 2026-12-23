
import pandas as pd
import ast
import matplotlib.pyplot as plt
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "IT_vacancies_reduced.csv"
OUTPUT_DIR = BASE_DIR / "analysis"
OUTPUT_DIR.mkdir(exist_ok=True)

COLUMNS = ["vacancy_id", "title", "salary_from", "salary_to", "experience",
           "employment", "skills", "city", "roles", "categories",
           "industry", "published_at"]

df = pd.read_csv(DATA_PATH, header=None, names=COLUMNS)
df = df.drop_duplicates(subset="vacancy_id")

def safe_parse(x):
    if pd.isna(x):
        return []
    try:
        r = ast.literal_eval(str(x))
        return r if isinstance(r, list) else []
    except:
        return []

df["skills"] = df["skills"].apply(safe_parse)
df["roles"] = df["roles"].apply(safe_parse)
df["salary_from"] = pd.to_numeric(df["salary_from"], errors='coerce')
df["salary_to"] = pd.to_numeric(df["salary_to"], errors='coerce')
df["salary_mid"] = df[["salary_from", "salary_to"]].mean(axis=1, skipna=True)

print(f"✅ Загружено {len(df)} вакансий")

# 1. Топ ролей
roles_count = df.roles.explode().value_counts().head(10)
plt.figure(figsize=(10, 6))
roles_count.plot.barh(color='skyblue')
plt.title("Топ-10 ролей в IT-вакансиях")
plt.xlabel("Количество вакансий")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "top_roles.png", dpi=150)
print("📊 Сохранено: top_roles.png")

# 2. Топ навыков
all_skills = df.skills.explode().value_counts().head(15)
plt.figure(figsize=(10, 6))
all_skills.plot.barh(color='coral')
plt.title("Топ-15 навыков в IT")
plt.xlabel("Количество упоминаний")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "top_skills.png", dpi=150)
print("📊 Сохранено: top_skills.png")

# 3. Зарплаты по ролям
salary_by_role = df.explode("roles").groupby("roles")["salary_mid"].median().sort_values(ascending=False).head(10)
plt.figure(figsize=(10, 6))
salary_by_role.plot.barh(color='lightgreen')
plt.title("Медианная зарплата по ролям")
plt.xlabel("Зарплата (руб)")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "salary_by_role.png", dpi=150)
print("📊 Сохранено: salary_by_role.png")

# 4. Зарплаты по опыту
salary_by_exp = df.groupby("experience")["salary_mid"].median()
plt.figure(figsize=(8, 5))
salary_by_exp.plot.bar(color='orange')
plt.title("Медианная зарплата по опыту")
plt.ylabel("Зарплата (руб)")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "salary_by_experience.png", dpi=150)
print("📊 Сохранено: salary_by_experience.png")

print("\n✅ Анализ завершён! Графики в папке analysis/")
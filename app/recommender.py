import ast
import pandas as pd
from pathlib import Path
import requests

class ITRecommender:
    """Рекомендательная система на основе реальных вакансий hh.ru."""

    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.columns = [
            "vacancy_id", "title", "salary_from", "salary_to", "experience",
            "employment", "skills", "city", "roles", "categories",
            "industry", "published_at",
        ]
        self.df = None
        self.role_skills = {}
        self.role_salaries = {}
        self.role_top_skills = {}
        self.role_vacancy_counts = {}

        self._load_and_prepare_data()

    def _safe_parse_list(self, x):
        """Превращает ячейку CSV в список строк."""
        if x is None:
            return []
        if isinstance(x, float) and pd.isna(x):
            return []
        if isinstance(x, list):
            return [str(s).strip() for s in x if str(s).strip()]

        x_str = str(x).strip()
        if x_str == "" or x_str == "[]" or x_str.lower() == "nan":
            return []

        try:
            result = ast.literal_eval(x_str)
            if isinstance(result, list):
                return [str(s).strip() for s in result if str(s).strip()]
            return [x_str]
        except (ValueError, SyntaxError):
            return [x_str]

    def _load_and_prepare_data(self):
        """Читает CSV, чистит, строит вспомогательные словари.
        Оптимизировано через explode+groupby вместо циклов."""
        print("[1/6] Читаю CSV...")
        self.df = pd.read_csv(self.csv_path, header=None, names=self.columns)
        print(f"      Строк: {len(self.df)}")

        print("[2/6] Удаляю дубликаты...")
        self.df = self.df.drop_duplicates(subset="vacancy_id")

        print("[3/6] Парсю списки навыков и ролей...")
        self.df["skills"] = self.df["skills"].apply(self._safe_parse_list)
        self.df["roles"] = self.df["roles"].apply(self._safe_parse_list)

        print("[4/6] Конвертирую зарплаты в числа...")
        self.df["salary_from"] = pd.to_numeric(self.df["salary_from"], errors="coerce")
        self.df["salary_to"] = pd.to_numeric(self.df["salary_to"], errors="coerce")
        self.df["salary_mid"] = self.df[["salary_from", "salary_to"]].mean(axis=1, skipna=True)

        print("[5/6] Строю словари по ролям (через explode)...")
        # Разворачиваем роли и навыки в длинные таблицы — это быстро
        df_roles = self.df.explode("roles").dropna(subset=["roles"])
        df_roles["roles"] = df_roles["roles"].astype(str).str.strip()

        # Количество вакансий по ролям
        self.role_vacancy_counts = df_roles["roles"].value_counts().to_dict()

        # Медианная зарплата по ролям
        salary_by_role = (
            df_roles.groupby("roles")["salary_mid"]
            .median()
            .to_dict()
        )
        self.role_salaries = salary_by_role

        # Навыки по ролям: explode skills, groupby roles
        df_skills = (
            df_roles.explode("skills")
            .dropna(subset=["skills"])
        )
        df_skills["skills"] = df_skills["skills"].astype(str).str.strip().str.lower()

        # Собираем set навыков по каждой роли
        role_skills_dict = (
            df_skills.groupby("roles")["skills"]
            .apply(lambda s: set(s.tolist()))
            .to_dict()
        )
        self.role_skills = role_skills_dict

        # Топ-10 навыков по ролям (по частоте)
        top_skills_dict = (
            df_skills.groupby("roles")["skills"]
            .value_counts()
            .groupby(level=0)
            .head(10)
        )
        self.role_top_skills = {}
        for (role, skill), count in top_skills_dict.items():
            if role not in self.role_top_skills:
                self.role_top_skills[role] = []
            self.role_top_skills[role].append({"name": skill, "count": int(count)})

        print("[6/6] Готово!")
        print(f"      Уникальных ролей: {len(self.role_skills)}")
        print(f"      Вакансий: {len(self.df)}")

    def get_hh_stats(self, role: str):
        """Получает актуальную статистику с hh.ru API."""
        url = "https://api.hh.ru/vacancies"
        params = {
            "text": role,
            "per_page": 1,
            "only_with_salary": True
        }
        try:
            response = requests.get(url, params=params, timeout=5)
            if response.status_code == 200:
                data = response.json()
                return {
                    "found": data.get("found", 0),
                    "pages": data.get("pages", 0)
                }
        except:
            pass
        return {"found": 0, "pages": 0}

    def get_recommendations(self, user_skills: list, top_n: int = 3):
        """Возвращает top_n ролей, наиболее подходящих под навыки пользователя."""
        if not user_skills:
            return []

        user_set = set(str(s).strip().lower() for s in user_skills if str(s).strip())

        results = []
        for role, skills in self.role_skills.items():
            if not skills:
                continue

            matched = user_set.intersection(skills)
            score = len(matched) / max(len(skills), 1)
            if score == 0:
                continue

            missing = skills - user_set

            results.append({
                "role": role,
                "score": round(score, 3),
                "matched_skills": sorted(matched),
                "missing_skills": sorted(missing)[:10],
                "median_salary": self.role_salaries.get(role, 0),
                "top_skills": self.role_top_skills.get(role, []),
                "vacancy_count": self.role_vacancy_counts.get(role, 0),
            })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_n]

    def get_analytics_data(self):
        """Возвращает данные для страницы аналитики."""
        # Топ-10 ролей по количеству вакансий
        top_roles = sorted(
            self.role_vacancy_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]

        # Топ-15 навыков в целом
        all_skills = self.df["skills"].explode().dropna()
        top_skills = all_skills.value_counts().head(15).to_dict()

        # Зарплаты считаем только по ролям, где вакансий >= 30,
        # иначе медиана по 1-2 вакансиям искажает картину
        MIN_VACANCIES = 30
        salary_by_role = {
            role: sal
            for role, sal in self.role_salaries.items()
            if sal and sal > 0
               and self.role_vacancy_counts.get(role, 0) >= MIN_VACANCIES
        }
        salary_by_role = dict(
            sorted(salary_by_role.items(), key=lambda x: x[1], reverse=True)[:10]
        )

        return {
            "top_roles": top_roles,
            "top_skills": top_skills,
            "salary_by_role": salary_by_role,
            "total_vacancies": len(self.df),
            "total_roles": len(self.role_skills),
        }

        all_skills = self.df["skills"].explode().dropna()
        top_skills = all_skills.value_counts().head(15).to_dict()

        salary_by_role = {
            role: self.role_salaries[role]
            for role in sorted(self.role_salaries, key=self.role_salaries.get, reverse=True)[:10]
            if self.role_salaries[role] > 0
        }

        return {
            "top_roles": top_roles,
            "top_skills": top_skills,
            "salary_by_role": salary_by_role,
            "total_vacancies": len(self.df),
            "total_roles": len(self.role_skills),
        }
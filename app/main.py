import json
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from .recommender import ITRecommender
from .quiz import ITQuiz
from .roadmaps import get_roadmap

app = FastAPI(title="IT-Navigator", description="Помощник в выборе IT-профессии")

# Пути проекта
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "IT_vacancies_reduced.csv"
TEMPLATES_DIR = BASE_DIR / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Создаём объекты один раз при старте сервера
recommender = ITRecommender(str(DATA_PATH))
quiz = ITQuiz()


@app.get("/favicon.ico")
async def favicon():
    """SVG-иконка с ракетой, чтобы браузер не получал 404."""
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
           '<text y=".9em" font-size="90">🚀</text></svg>')
    return Response(content=svg, media_type="image/svg+xml")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Главная страница с тестом."""
    return templates.TemplateResponse(
        request,
        "index.html",
        {"quiz": quiz},
    )


@app.post("/result", response_class=HTMLResponse)
async def result(request: Request):
    """Обработка ответов теста и выдача рекомендаций."""
    form = await request.form()

    # Собираем ответы по индексам: {0: "вариант1", 1: "вариант2", ...}
    answers_by_index = {}
    for i in range(len(quiz.questions)):
        key = f"q{i}"
        if key in form:
            answers_by_index[i] = form[key]

    user_skills = quiz.get_all_skills(answers_by_index)

    # Если пользователь ничего не выбрал — дефолтные навыки
    if not user_skills:
        user_skills = ["Python", "SQL", "Git"]

    recommendations = recommender.get_recommendations(user_skills, top_n=3)

    # Добавляем roadmap к каждой рекомендации
    for rec in recommendations:
        rec["roadmap"] = get_roadmap(rec["role"])

    return templates.TemplateResponse(
        request,
        "result.html",
        {
            "recommendations": recommendations,
            "user_skills": user_skills,
        },
    )


@app.get("/analytics", response_class=HTMLResponse)
async def analytics(request: Request):
    """Страница с аналитикой по рынку IT."""
    data = recommender.get_analytics_data()

    # Считаем максимумы для шкал прогресса
    max_vacancies = data["top_roles"][0][1] if data["top_roles"] else 1
    max_skills_count = max(data["top_skills"].values()) if data["top_skills"] else 1
    max_salary = max(data["salary_by_role"].values()) if data["salary_by_role"] else 1

    return templates.TemplateResponse(
        request,
        "analytics.html",
        {
            "data": data,
            "max_vacancies": max_vacancies,
            "max_skills_count": max_skills_count,
            "max_salary": max_salary,
        },
    )


@app.post("/save_result")
async def save_result(request: Request):
    """Сохраняет результат теста в JSON-файл."""
    form = await request.form()
    result = {
        "timestamp": datetime.now().isoformat(),
        "skills": form.get("skills", ""),
        "recommended_role": form.get("role", ""),
        "score": form.get("score", ""),
    }

    results_file = BASE_DIR / "results.json"
    with open(results_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")

    return {"status": "ok", "message": "Результат сохранён!"}


@app.get("/api/recommend")
async def api_recommend(skills: str):
    """API endpoint для получения рекомендаций (для будущего бота)."""
    skills_list = [s.strip() for s in skills.split(",")]
    recommendations = recommender.get_recommendations(skills_list, top_n=3)
    return {"recommendations": recommendations}


@app.get("/api/hh-stats/{role}")
async def hh_stats(role: str):
    """API endpoint для получения актуальной статистики с hh.ru (стороннее API)."""
    stats = recommender.get_hh_stats(role)
    return {"role": role, "stats": stats}
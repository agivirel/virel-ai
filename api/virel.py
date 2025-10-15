from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os

# ✅ Импортируем безопасно (если модулей нет при деплое, не ломаем API)
try:
    from modules.rag_engine import retrieve_context
    from modules.llm_engine import generate_answer
except Exception as e:
    print(f"⚠️ Модули не найдены или не загружены: {e}")
    retrieve_context = lambda q: "Меморандум временно недоступен."
    generate_answer = lambda q, c: f"VIREL получила запрос: {q}. (Ответ формируется без LLM)"

app = FastAPI(title="VIREL AGI Backend")

# --- Разрешим запросы от фронта ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # при деплое укажи домен, например ["https://virel-ai.vercel.app"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Модель запроса от клиента ---
class Query(BaseModel):
    query: str

@app.post("/ask")
async def ask_virel(data: Query):
    """Главная точка общения VIREL"""
    question = data.query.strip()
    if not question:
        return {"reply": "Пожалуйста, сформулируйте вопрос."}

    # 1️⃣ Получаем релевантные фрагменты из меморандума
    context = retrieve_context(question)

    # 2️⃣ Генерируем ответ
    reply = generate_answer(question, context)

    return {"reply": reply}

@app.get("/")
def home():
    return {"VIREL": "AGI Alliance Group backend operational ✅"}


# ✅ Добавляем обработчик для Vercel (Serverless function handler)
# Это нужно, чтобы FastAPI корректно работал на Vercel
# (где каждый endpoint — это серверлесс-функция)
from fastapi.middleware.wsgi import WSGIMiddleware

def handler(request, context):
    """Vercel entrypoint"""
    return app(request.scope, request.receive, request.send)

from fastapi import FastAPI
from api.routes import router
from database.db import init_db

app = FastAPI(title="Bot Telegram Sales API")

init_db()
app.include_router(router, prefix="/api")

@app.get("/")
def root():
    return {"status": "ok", "pesan": "API Bot Telegram Sales berjalan."}
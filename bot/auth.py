from telegram import Update
from core.config import settings
from database.db import SessionLocal
from database import crud


def is_sales(update: Update) -> bool:
    db = SessionLocal()
    try:
        user = crud.get_user(db, str(update.effective_user.id))
        return user is not None and user.aktif == 1 and user.status == "approved"
    finally:
        db.close()


def is_admin(update: Update) -> bool:
    username = (update.effective_user.username or "").lower()
    if username in settings.admin_list:
        return True
    db = SessionLocal()
    try:
        return crud.is_admin(db, str(update.effective_user.id))
    finally:
        db.close()
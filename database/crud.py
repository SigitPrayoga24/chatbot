from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from database.models import Laporan, User


# ── Laporan ────────────────────────────────────────────

def simpan_laporan(db: Session, data: dict) -> Laporan:
    laporan = Laporan(**data)
    db.add(laporan)
    db.commit()
    db.refresh(laporan)
    return laporan


def update_no_tiket(db: Session, message_id: int, no_tiket: str):
    laporan = db.query(Laporan).filter(Laporan.message_id == message_id).first()
    if laporan:
        laporan.no_tiket = no_tiket
        laporan.status = "done"
        db.commit()
        db.refresh(laporan)
    return laporan


def get_semua_laporan(db: Session, tipe: str = None, status: str = None, periode: str = None) -> list[Laporan]:
    q = db.query(Laporan)
    if tipe:
        q = q.filter(Laporan.tipe == tipe)
    if status:
        q = q.filter(Laporan.status == status)

    if periode == "minggu":
        batas = datetime.now() - timedelta(days=7)
        q = q.filter(Laporan.waktu >= batas)
    elif periode == "bulan":
        sekarang = datetime.now()
        awal_bulan = sekarang.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        q = q.filter(Laporan.waktu >= awal_bulan)

    return q.order_by(Laporan.waktu.desc()).all()


def get_laporan_by_tiket(db: Session, no_tiket: str) -> Laporan | None:
    return db.query(Laporan).filter(Laporan.no_tiket == no_tiket).first()


# ── User ───────────────────────────────────────────────

def get_user(db: Session, telegram_id: str) -> User | None:
    return db.query(User).filter(User.telegram_id == telegram_id).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def buat_user(db: Session, telegram_id: str, username: str, nama: str,
              role: str = "sales", status: str = "pending") -> User:
    user = User(telegram_id=telegram_id, username=username, nama=nama, role=role, status=status)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def set_status_user(db: Session, user_id: int, status: str) -> User | None:
    user = get_user_by_id(db, user_id)
    if user:
        user.status = status
        user.aktif = 1 if status == "approved" else 0
        db.commit()
        db.refresh(user)
    return user


def is_admin(db: Session, telegram_id: str) -> bool:
    user = get_user(db, telegram_id)
    return user is not None and user.role == "admin" and user.aktif == 1
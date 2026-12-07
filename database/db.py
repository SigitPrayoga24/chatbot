from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Buat semua tabel jika belum ada, lalu jalankan migrasi ringan."""
    from database.models import Base
    Base.metadata.create_all(bind=engine)
    _migrate_user_status()
    _migrate_laporan_bukti_usaha()


def _migrate_user_status():
    """Tambahkan kolom status ke tabel users jika belum ada.

    Akun admin lama otomatis dianggap approved. Akun sales lama di-reset
    ke status rejected (aktif=0) supaya wajib daftar ulang & disetujui admin.
    """
    with engine.connect() as conn:
        kolom = [row[1] for row in conn.execute(text("PRAGMA table_info(users)"))]
        if "status" not in kolom:
            conn.execute(text("ALTER TABLE users ADD COLUMN status VARCHAR(20) DEFAULT 'pending'"))
            conn.execute(text("UPDATE users SET status = 'approved' WHERE role = 'admin'"))
            conn.execute(text("UPDATE users SET status = 'rejected', aktif = 0 WHERE role = 'sales'"))
            conn.commit()


def _migrate_laporan_bukti_usaha():
    """Tambahkan kolom bukti_usaha ke tabel laporan jika belum ada."""
    with engine.connect() as conn:
        kolom = [row[1] for row in conn.execute(text("PRAGMA table_info(laporan)"))]
        if "bukti_usaha" not in kolom:
            conn.execute(text("ALTER TABLE laporan ADD COLUMN bukti_usaha VARCHAR(300)"))
            conn.commit()
from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()


class Laporan(Base):
    __tablename__ = "laporan"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    no_tiket    = Column(String(50), nullable=True)
    sales       = Column(String(100), nullable=False)
    customer    = Column(String(100), nullable=False)
    no_internet = Column(String(100), nullable=True)   # ← baru: ID pelanggan ISP
    tipe        = Column(String(20), nullable=False)
    paket       = Column(String(200), nullable=True)   # ← baru: paket internet
    alasan      = Column(String(200), nullable=True)   # ← baru: alasan UP/DOWN
    bukti_usaha = Column(String(300), nullable=True)   # file_id foto bukti usaha (khusus upgrade)
    do_up       = Column(String(200), nullable=True)
    ganguan     = Column(String(200), nullable=True)
    detail      = Column(Text, nullable=True)
    waktu       = Column(DateTime, default=datetime.now)
    message_id  = Column(Integer, nullable=True)
    chat_id     = Column(String(50), nullable=True)
    status      = Column(String(20), default="pending")


class User(Base):
    __tablename__ = "users"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(String(50), unique=True, nullable=False)
    username    = Column(String(100), nullable=True)
    nama        = Column(String(100), nullable=False)
    role        = Column(String(20), default="sales")
    status      = Column(String(20), default="pending")  # pending | approved | rejected
    aktif       = Column(Integer, default=1)
    dibuat      = Column(DateTime, default=datetime.now)
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.schemas import ChatRequest, ChatResponse, LaporanResponse
from core.ai_agent import tanya_ai, format_data_untuk_ai
from database.db import get_db
from database import crud

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat_admin(req: ChatRequest, db: Session = Depends(get_db)):
    """Admin chat dengan AI agent."""
    semua = crud.get_semua_laporan(db)
    konteks = format_data_untuk_ai(semua)
    jawaban = tanya_ai(req.pesan, konteks)
    return ChatResponse(jawaban=jawaban)


@router.get("/laporan", response_model=list[LaporanResponse])
def list_laporan(
    tipe: str = None,
    status: str = None,
    db: Session = Depends(get_db),
):
    """Ambil semua laporan, opsional filter tipe/status."""
    return crud.get_semua_laporan(db, tipe=tipe, status=status)


@router.get("/laporan/{no_tiket}", response_model=LaporanResponse)
def detail_laporan(no_tiket: str, db: Session = Depends(get_db)):
    """Detail laporan berdasarkan no tiket."""
    return crud.get_laporan_by_tiket(db, no_tiket)
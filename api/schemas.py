from pydantic import BaseModel
from datetime import datetime


class ChatRequest(BaseModel):
    pesan: str


class ChatResponse(BaseModel):
    jawaban: str


class LaporanResponse(BaseModel):
    id:         int
    no_tiket:   str | None
    sales:      str
    customer:   str
    tipe:       str
    do_up:      str | None
    ganguan:    str | None
    detail:     str | None
    waktu:      datetime
    status:     str

    class Config:
        from_attributes = True
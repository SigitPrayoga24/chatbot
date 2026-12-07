from datetime import datetime
from core.constants import TIPE_LAPORAN, FIELD_TIPE


def format_waktu(dt: datetime = None) -> str:
    if dt is None:
        dt = datetime.now()
    return dt.strftime("%d/%m/%Y %H:%M")


def format_laporan_grup(data: dict) -> str:
    tipe  = data.get("tipe", "")
    waktu = format_waktu()

    if tipe in ("upgrade", "downgrade"):
        return (
            f"📋 *Laporan Baru \u2014 {tipe.capitalize()}*\n"
            f"━━━━━━━━━━━━━━━━━\n"
            f"Sales          : {data.get('sales', '-')}\n"
            f"Instansi       : {data.get('customer', '-')}\n"
            f"No Internet    : {data.get('no_internet', '-')}\n"
            f"Tipe           : {tipe.capitalize()}\n"
            f"Paket          : {data.get('paket', '-')}\n"
            f"Alasan         : {data.get('alasan', '-')}\n"
            f"Waktu          : {waktu}\n"
            f"━━━━━━━━━━━━━━━━━\n"
            f"_Reply pesan ini dengan no tiket untuk menyimpan ke database_"
        )
    else:
        label = "Keluhan" if tipe == "keluhan" else "Cabutan"
        return (
            f"📋 *Laporan Baru \u2014 {label}*\n"
            f"━━━━━━━━━━━━━━━━━\n"
            f"Sales          : {data.get('sales', '-')}\n"
            f"Instansi       : {data.get('customer', '-')}\n"
            f"No Internet    : {data.get('no_internet', '-')}\n"
            f"Tipe           : {label}\n"
            f"Alasan         : {data.get('ganguan', '-')}\n"
            f"Waktu          : {waktu}\n"
            f"━━━━━━━━━━━━━━━━━\n"
            f"_Reply pesan ini dengan no tiket untuk menyimpan ke database_"
        )
    
import re

def parse_no_tiket(teks: str) -> str | None:
    # Cocok dengan format: UP-001, KLH-0015, UTH-099342, atau teks bebas apapun
    # Ambil kata pertama yang tidak kosong sebagai no tiket
    teks = teks.strip()
    if not teks:
        return None
    
    # Coba pattern standar dulu: huruf-angka
    match = re.search(r'[A-Za-z]{2,}-\d+', teks)
    if match:
        return match.group(0).upper()
    
    # Kalau tidak ada pattern, ambil kata pertama saja
    kata_pertama = teks.split()[0]
    if kata_pertama:
        return kata_pertama.upper()
    
    return None
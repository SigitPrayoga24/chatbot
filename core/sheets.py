import json
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from core.config import settings

SCOPE = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive",
]

HEADER = ["No", "No Tiket", "Sales", "Instansi", "Tipe", "No Internet", "Paket", "Alasan", "Waktu", "Status", "MsgID"]


def get_sheet():
    if settings.GOOGLE_CREDENTIALS_JSON:
        creds_dict = json.loads(settings.GOOGLE_CREDENTIALS_JSON)
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, SCOPE)
    else:
        creds = ServiceAccountCredentials.from_json_keyfile_name(
            settings.GOOGLE_CREDENTIALS_PATH, SCOPE
        )
    client = gspread.authorize(creds)
    sheet  = client.open_by_key(settings.SPREADSHEET_ID).sheet1

    # Buat header kalau sheet masih kosong
    if not sheet.get_all_values():
        sheet.insert_row(HEADER, 1)

    return sheet


def tambah_baris(laporan) -> None:
    try:
        sheet    = get_sheet()
        semua    = sheet.get_all_values()
        no_urut  = len(semua)  # baris ke-n (header = baris 1)

        sheet.append_row([
            no_urut,
            laporan.no_tiket    or "",
            laporan.sales       or "",
            laporan.customer    or "",
            laporan.tipe        or "",
            laporan.no_internet or "",
            laporan.paket       or "",
            laporan.alasan      or laporan.ganguan or "",
            laporan.waktu.strftime("%d/%m/%Y %H:%M") if laporan.waktu else "",
            laporan.status      or "pending",
        ])
        print(f"[SHEETS] Baris ditambahkan: {laporan.customer}")

    except Exception as e:
        print(f"[SHEETS ERROR] tambah_baris: {e}")


def update_baris_tiket(no_tiket: str) -> None:
    try:
        sheet = get_sheet()
        # Cari no_tiket di kolom B (kolom 2)
        cell  = sheet.find(no_tiket, in_column=2)
        if cell:
            sheet.update_cell(cell.row, 10, "done")  # kolom 10 = Status
            print(f"[SHEETS] Status diupdate: {no_tiket}")
        else:
            # Kalau belum ada no tiket, cari baris yang no_tiket-nya kosong
            # dan update kolom B + kolom 10
            semua = sheet.get_all_values()
            for i, baris in enumerate(semua[1:], start=2):  # skip header
                if baris[1] == "":  # kolom B kosong
                    sheet.update_cell(i, 2, no_tiket)
                    sheet.update_cell(i, 10, "done")
                    print(f"[SHEETS] No tiket diisi di baris {i}: {no_tiket}")
                    break

    except Exception as e:
        print(f"[SHEETS ERROR] update_baris_tiket: {e}")
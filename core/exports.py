import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from datetime import datetime
import os

EXPORT_DIR = "exports"
os.makedirs(EXPORT_DIR, exist_ok=True)


def buat_excel(data: list, judul: str = "Rekap Laporan") -> str:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Laporan"

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="1F4E79")
    center      = Alignment(horizontal="center", vertical="center")

    header = ["No", "No Tiket", "Sales", "Instansi", "Tipe", "No Internet", "Paket", "Alasan", "Waktu", "Status"]
    ws.append(header)

    for col_num in range(1, len(header) + 1):
        cell = ws.cell(row=1, column=col_num)
        cell.font      = header_font
        cell.fill      = header_fill
        cell.alignment = center

    for i, l in enumerate(data, 1):
        ws.append([
            i,
            l.no_tiket or "-",
            l.sales    or "-",
            l.customer or "-",
            l.tipe     or "-",
            l.no_internet or "-",
            l.paket    or "-",
            l.alasan   or l.ganguan or "-",
            l.waktu.strftime("%d/%m/%Y %H:%M") if l.waktu else "-",
            l.status   or "-",
        ])
        if i % 2 == 0:
            for col in range(1, 11):
                ws.cell(row=i + 1, column=col).fill = PatternFill("solid", fgColor="DCE6F1")

    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    filename = f"{EXPORT_DIR}/rekap_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    wb.save(filename)
    return filename


def buat_pdf(data: list, judul: str = "Rekap Laporan") -> str:
    filename = f"{EXPORT_DIR}/rekap_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    doc = SimpleDocTemplate(
        filename,
        pagesize=landscape(A4),
        leftMargin=15,
        rightMargin=15,
        topMargin=20,
        bottomMargin=20,
    )

    styles  = getSampleStyleSheet()
    content = []

    content.append(Paragraph(f"<b>{judul}</b>", styles["Title"]))
    content.append(Paragraph(
        f"Dicetak: {datetime.now().strftime('%d/%m/%Y %H:%M')} | Total: {len(data)} laporan",
        styles["Normal"]
    ))
    content.append(Spacer(1, 12))

    header = ["No", "No Tiket", "Sales", "Instansi", "Tipe", "No Internet", "Paket", "Alasan", "Waktu", "Status"]
    rows   = [header]

    for i, l in enumerate(data, 1):
        rows.append([
            str(i),
            l.no_tiket    or "-",
            l.sales       or "-",
            l.customer    or "-",
            l.tipe        or "-",
            l.no_internet or "-",
            l.paket       or "-",
            l.alasan      or l.ganguan or "-",
            l.waktu.strftime("%d/%m/%Y %H:%M") if l.waktu else "-",
            l.status      or "-",
        ])

    col_widths = [20, 65, 70, 75, 50, 85, 100, 100, 80, 50]
    table      = Table(rows, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND",     (0, 0), (-1, 0),  colors.HexColor("#1F4E79")),
        ("TEXTCOLOR",      (0, 0), (-1, 0),  colors.white),
        ("FONTNAME",       (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",       (0, 0), (-1, -1), 7),
        ("ALIGN",          (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",         (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#DCE6F1")]),
        ("GRID",           (0, 0), (-1, -1), 0.4, colors.grey),
        ("ROWHEIGHT",      (0, 0), (-1, -1), 20),
        ("WORDWRAP",       (0, 0), (-1, -1), True),
    ]))
    content.append(table)
    doc.build(content)
    return filename
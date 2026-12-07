from openai import OpenAI
from core.config import settings

client = OpenAI(
    api_key=settings.ANTHROPIC_API_KEY,
    base_url="https://api.groq.com/openai/v1",
)

SYSTEM_PROMPT = """
Kamu adalah AI Agent asisten untuk supervisor/admin sistem laporan sales ISP.
Kamu memiliki akses ke data laporan yang diberikan sebagai konteks.
Jawab pertanyaan dengan ringkas, natural, dan dalam bahasa Indonesia.
Jika diminta buat ringkasan atau analisis, format dengan rapi.
Jika data tidak tersedia, katakan dengan jujur.
"""


def tanya_ai(pesan: str, konteks_data: str = "") -> str:
    prompt = pesan
    if konteks_data:
        prompt = f"Data laporan terkini:\n{konteks_data}\n\nPertanyaan: {pesan}"

    response = client.chat.completions.create(
        model=settings.ANTHROPIC_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        max_tokens=1000,
    )
    return response.choices[0].message.content


def format_data_untuk_ai(laporan_list: list) -> str:
    if not laporan_list:
        return "Tidak ada data laporan."

    baris = []
    for l in laporan_list:
        baris.append(
            f"- [{l.tipe.upper()}] {l.customer} | Sales: {l.sales} | "
            f"Tiket: {l.no_tiket or 'belum ada'} | Status: {l.status} | "
            f"Waktu: {l.waktu.strftime('%d/%m/%Y %H:%M')}"
        )
    return "\n".join(baris)
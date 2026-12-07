from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode

from bot.keyboards import keyboard_pop_uup
from core.utils import format_laporan_grup, parse_no_tiket
from core.config import settings
from core.exports import buat_excel, buat_pdf
from core.sheets import tambah_baris, update_baris_tiket
from database.db import SessionLocal
from database import crud
from database.models import User as UserModel
from core.ai_agent import tanya_ai, format_data_untuk_ai

(
    TUNGGU_ROLE,
    TUNGGU_NAMA_SALES,
    TUNGGU_CUSTOMER,
    TUNGGU_DETAIL,
    TUNGGU_DO_UP,
    TUNGGU_GANGUAN,
    TUNGGU_ADMIN_PASSWORD,
    TUNGGU_NO_INTERNET,
    TUNGGU_PAKET,
    TUNGGU_ALASAN,
    TUNGGU_KONFIRMASI,
    TUNGGU_EDIT,
    TUNGGU_PERTANYAAN_AI,
    TUNGGU_NAMA_DAFTAR,
    TUNGGU_BUKTI_USAHA,
) = range(15)


# ── Helper review ──────────────────────────────────────
def tampil_review(data: dict) -> tuple[str, InlineKeyboardMarkup]:
    tipe = data.get("tipe", "")
    label = {"upgrade": "Upgrade", "downgrade": "Downgrade",
             "keluhan": "Keluhan", "cabutan": "Cabutan"}.get(tipe, tipe)

    if tipe in ("upgrade", "downgrade"):
        baris_bukti = "\nBukti Usaha : ✅ Terlampir\n" if data.get("bukti_usaha") else "\n"
        teks = (
            f"📝 Review Laporan\n"
            f"━━━━━━━━━━━━━━━━━\n"
            f"Sales       : {data.get('nama_sales', '-')}\n"
            f"Instansi    : {data.get('customer', '-')}\n"
            f"No Internet : {data.get('no_internet', '-')}\n"
            f"Tipe        : {label}\n"
            f"Paket       : {data.get('paket', '-')}\n"
            f"Alasan      : {data.get('alasan', '-')}"
            f"{baris_bukti}"
            f"━━━━━━━━━━━━━━━━━\n"
            f"Pastikan data sudah benar sebelum dikirim."
        )
        tombol = InlineKeyboardMarkup([
            [InlineKeyboardButton("✏️ Edit Sales",       callback_data="edit_sales"),
             InlineKeyboardButton("✏️ Edit Instansi",    callback_data="edit_customer")],
            [InlineKeyboardButton("✏️ Edit No Internet", callback_data="edit_no_internet"),
             InlineKeyboardButton("✏️ Edit Paket",       callback_data="edit_paket")],
            [InlineKeyboardButton("✏️ Edit Alasan",      callback_data="edit_alasan")],
            [InlineKeyboardButton("✅ Kirim ke Grup",    callback_data="submit_laporan")],
            [InlineKeyboardButton("🗑️ Batalkan",        callback_data="hapus_laporan")],
        ])
    else:
        teks = (
            f"📝 Review Laporan\n"
            f"━━━━━━━━━━━━━━━━━\n"
            f"Sales       : {data.get('nama_sales', '-')}\n"
            f"Instansi    : {data.get('customer', '-')}\n"
            f"No Internet : {data.get('no_internet', '-')}\n"
            f"Tipe        : {label}\n"
            f"Alasan      : {data.get('ganguan', '-')}\n"
            f"━━━━━━━━━━━━━━━━━\n"
            f"Pastikan data sudah benar sebelum dikirim."
        )
        tombol = InlineKeyboardMarkup([
            [InlineKeyboardButton("✏️ Edit Sales",       callback_data="edit_sales"),
             InlineKeyboardButton("✏️ Edit Instansi",    callback_data="edit_customer")],
            [InlineKeyboardButton("✏️ Edit No Internet", callback_data="edit_no_internet"),
             InlineKeyboardButton("✏️ Edit Alasan",      callback_data="edit_alasan")],
            [InlineKeyboardButton("✅ Kirim ke Grup",    callback_data="submit_laporan")],
            [InlineKeyboardButton("🗑️ Batalkan",        callback_data="hapus_laporan")],
        ])
    return teks, tombol


async def kirim_review(update: Update, ctx: ContextTypes.DEFAULT_TYPE, teks: str, tombol: InlineKeyboardMarkup):
    """Tampilkan review sebagai foto (kalau ada bukti usaha) atau teks biasa."""
    bukti = ctx.user_data.get("bukti_usaha")
    if bukti:
        await update.message.reply_photo(photo=bukti, caption=teks, reply_markup=tombol)
    else:
        await update.message.reply_text(teks, reply_markup=tombol)


async def edit_pesan_review(query, teks: str, **kwargs):
    """Edit pesan review, mendukung pesan teks maupun pesan foto (bukti usaha)."""
    if query.message.photo:
        await query.edit_message_caption(caption=teks, **kwargs)
    else:
        await query.edit_message_text(teks, **kwargs)


# ── Helper kirim ke grup ───────────────────────────────
async def kirim_laporan_ke_grup(ctx, data: dict):
    teks = format_laporan_grup(data)
    bukti_usaha = data.get("bukti_usaha")
    if bukti_usaha:
        pesan = await ctx.bot.send_photo(
            chat_id=settings.GROUP_ID,
            photo=bukti_usaha,
            caption=teks,
            parse_mode=ParseMode.MARKDOWN,
        )
    else:
        pesan = await ctx.bot.send_message(
            chat_id=settings.GROUP_ID,
            text=teks,
            parse_mode=ParseMode.MARKDOWN,
        )

    db = SessionLocal()
    try:
        laporan = crud.simpan_laporan(db, {
            "sales":       data.get("nama_sales"),
            "customer":    data.get("customer"),
            "no_internet": data.get("no_internet"),
            "tipe":        data.get("tipe"),
            "paket":       data.get("paket"),
            "alasan":      data.get("alasan"),
            "bukti_usaha": bukti_usaha,
            "do_up":       data.get("do_up"),
            "ganguan":     data.get("ganguan"),
            "detail":      None,
            "message_id":  pesan.message_id,
            "chat_id":     str(settings.GROUP_ID),
        })
        tambah_baris(laporan)

        # Kirim notifikasi ke semua admin berdasarkan ADMIN_USERNAMES di .env
        tipe = data.get("tipe", "").capitalize()
        nama = data.get("nama_sales", "-")
        toko = data.get("customer", "-")
        daftar_admin_username = [
            u.strip().lower() for u in settings.ADMIN_USERNAMES.split(",")
        ]
        semua_admin = db.query(UserModel).filter(
            UserModel.aktif == 1
        ).all()

        for admin in semua_admin:
            if (admin.username or "").lower() in daftar_admin_username:
                try:
                    await ctx.bot.send_message(
                        chat_id=admin.telegram_id,
                        text=(
                            f"🔔 Laporan baru masuk!\n\n"
                            f"Sales     : {nama}\n"
                            f"Instansi  : {toko}\n"
                            f"Tipe      : {tipe}\n\n"
                            f"Ketik /start untuk login dan balas tiket."
                        ),
                    )
                except Exception as e:
                    print(f"[NOTIF ERROR] Gagal kirim ke {admin.telegram_id}: {e}")
    finally:
        db.close()


# ── Helper notifikasi approval pendaftaran sales ───────
async def _kirim_kartu_approval(ctx, admin_telegram_id: str, calon: UserModel):
    tombol = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Setujui", callback_data=f"approve_user_{calon.id}"),
         InlineKeyboardButton("❌ Tolak",   callback_data=f"reject_user_{calon.id}")],
    ])
    try:
        await ctx.bot.send_message(
            chat_id=admin_telegram_id,
            text=(
                f"🆕 Pendaftaran sales menunggu persetujuan!\n\n"
                f"Nama     : {calon.nama}\n"
                f"Username : @{calon.username or '-'}\n"
                f"ID       : {calon.telegram_id}\n\n"
                f"Setujui pendaftaran ini?"
            ),
            reply_markup=tombol,
        )
    except Exception as e:
        print(f"[NOTIF ERROR] Gagal kirim approval ke {admin_telegram_id}: {e}")


async def kirim_notifikasi_approval(ctx, db, user: UserModel):
    """Broadcast notifikasi pendaftaran baru ke semua admin yang sudah pernah login."""
    daftar_admin_username = [
        u.strip().lower() for u in settings.ADMIN_USERNAMES.split(",")
    ]
    semua_admin = db.query(UserModel).filter(
        UserModel.role == "admin", UserModel.aktif == 1
    ).all()

    for admin in semua_admin:
        if (admin.username or "").lower() in daftar_admin_username:
            await _kirim_kartu_approval(ctx, admin.telegram_id, user)


async def kirim_pending_approval(ctx, db, admin_telegram_id: str):
    """Kirim ulang semua pendaftaran sales yang masih pending ke satu admin.

    Dipanggil saat admin login/dikenali, supaya pendaftaran yang notifikasinya
    gagal terkirim (karena waktu itu admin belum login) tetap muncul.
    """
    pending = db.query(UserModel).filter(
        UserModel.role == "sales", UserModel.status == "pending"
    ).all()
    for calon in pending:
        await _kirim_kartu_approval(ctx, admin_telegram_id, calon)


# ── /start ─────────────────────────────────────────────
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data.clear()
    tombol = [
        [InlineKeyboardButton("👤 Sales", callback_data="role_sales")],
        [InlineKeyboardButton("🔐 Admin", callback_data="role_admin")],
    ]
    await update.message.reply_text(
        "Selamat datang! Silakan pilih role:",
        reply_markup=InlineKeyboardMarkup(tombol),
    )
    return TUNGGU_ROLE


# ── /logout ────────────────────────────────────────────
async def cmd_logout(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data.clear()
    tg = update.effective_user
    db = SessionLocal()
    try:
        user = crud.get_user(db, str(tg.id))
        if user:
            user.role = "sales"
            db.commit()
    finally:
        db.close()

    tombol = [
        [InlineKeyboardButton("👤 Sales", callback_data="role_sales")],
        [InlineKeyboardButton("🔐 Admin", callback_data="role_admin")],
    ]
    await update.message.reply_text(
        "Kamu sudah logout.\nSilakan pilih role:",
        reply_markup=InlineKeyboardMarkup(tombol),
    )
    return TUNGGU_ROLE


# ── /getid ─────────────────────────────────────────────
async def cmd_getid(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    await update.message.reply_text(
        f"ID Chat ini: `{chat.id}`\n"
        f"Nama: {chat.title or chat.first_name}\n"
        f"Tipe: {chat.type}",
        parse_mode=ParseMode.MARKDOWN,
    )


# ── Tombol logout admin ────────────────────────────────
async def cb_logout_tombol(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    ctx.user_data.clear()
    tg = update.effective_user
    db = SessionLocal()
    try:
        user = crud.get_user(db, str(tg.id))
        if user:
            user.role = "sales"
            db.commit()
    finally:
        db.close()

    tombol = [
        [InlineKeyboardButton("👤 Sales", callback_data="role_sales")],
        [InlineKeyboardButton("🔐 Admin", callback_data="role_admin")],
    ]
    await query.edit_message_text(
        "Kamu sudah logout.\nSilakan pilih role:",
        reply_markup=InlineKeyboardMarkup(tombol),
    )


# ── Pilih role ─────────────────────────────────────────
async def cb_pilih_role(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    role = query.data.replace("role_", "")

    if role == "admin":
        await query.edit_message_text("🔐 Masukkan password admin:")
        return TUNGGU_ADMIN_PASSWORD

    tg = update.effective_user
    db = SessionLocal()
    try:
        user = crud.get_user(db, str(tg.id))
    finally:
        db.close()

    if user and user.role == "sales" and user.status == "approved":
        tombol = [[InlineKeyboardButton("📝 Buat Laporan", callback_data="mulai_laporan")]]
        await query.edit_message_text(
            f"👤 Selamat datang, *{user.nama}*!",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup(tombol),
        )
        return TUNGGU_ROLE

    if user and user.role == "sales" and user.status == "pending":
        await query.edit_message_text(
            "⏳ Pendaftaran kamu sedang menunggu persetujuan admin.\n"
            "Kamu akan mendapat notifikasi setelah disetujui."
        )
        return ConversationHandler.END

    await query.edit_message_text(
        "📝 Kamu belum terdaftar sebagai Sales.\n"
        "Silakan masukkan nama lengkap kamu untuk mendaftar:"
    )
    return TUNGGU_NAMA_DAFTAR


# ── Tombol "Buat Laporan" ───────────────────────────────
async def cb_mulai_laporan(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tg = update.effective_user

    db = SessionLocal()
    try:
        user = crud.get_user(db, str(tg.id))
    finally:
        db.close()

    if not user or user.role != "sales" or user.status != "approved":
        await query.edit_message_text(
            "❌ Kamu belum terdaftar/disetujui sebagai Sales.\nKetik /start untuk mendaftar."
        )
        return ConversationHandler.END

    await query.edit_message_text(
        "*Masukkan nama kamu:*",
        parse_mode=ParseMode.MARKDOWN,
    )
    return TUNGGU_NAMA_SALES


# ── Login Admin ────────────────────────────────────────
async def terima_password_admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    pw = update.message.text.strip()
    await update.message.delete()

    if pw != settings.ADMIN_PASSWORD:
        tombol = [[InlineKeyboardButton("🔄 Coba lagi", callback_data="role_admin")]]
        await update.message.reply_text(
            "❌ Password salah.",
            reply_markup=InlineKeyboardMarkup(tombol),
        )
        return TUNGGU_ROLE

    tg = update.effective_user
    db = SessionLocal()
    try:
        user = crud.get_user(db, str(tg.id))
        if not user:
            crud.buat_user(db, telegram_id=str(tg.id),
                           username=tg.username or "", nama=tg.full_name,
                           role="admin", status="approved")
        else:
            user.role = "admin"
            user.status = "approved"
            user.aktif = 1
            db.commit()

        await kirim_pending_approval(ctx, db, str(tg.id))
    finally:
        db.close()

    ctx.user_data["role"] = "admin"
    tombol = [
        [InlineKeyboardButton("📋 Semua",   callback_data="rekap_semua"),
         InlineKeyboardButton("🗓️ Minggu", callback_data="rekap_minggu"),
         InlineKeyboardButton("📅 Bulan",  callback_data="rekap_bulan")],
        [InlineKeyboardButton("⏳ Belum ada tiket", callback_data="rekap_pending")],
        [InlineKeyboardButton("✅ Sudah ada tiket", callback_data="rekap_done")],
        [InlineKeyboardButton("🤖 Tanya AI",        callback_data="tanya_ai")],
        [InlineKeyboardButton("🚪 Logout",          callback_data="logout_admin")],
    ]
    await update.message.reply_text(
        f"✅ Halo Admin *{tg.full_name}*! Pilih menu:",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(tombol),
    )
    return ConversationHandler.END


# ── Terima nama untuk pendaftaran sales ────────────────
async def terima_nama_daftar(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    nama = update.message.text.strip()
    tg = update.effective_user

    db = SessionLocal()
    try:
        user = crud.get_user(db, str(tg.id))
        if user:
            user.nama = nama
            user.username = tg.username or ""
            user.role = "sales"
            user.status = "pending"
            user.aktif = 0
            db.commit()
            db.refresh(user)
        else:
            user = crud.buat_user(db, telegram_id=str(tg.id),
                                   username=tg.username or "", nama=nama,
                                   role="sales", status="pending")
        await kirim_notifikasi_approval(ctx, db, user)
    finally:
        db.close()

    await update.message.reply_text(
        "✅ Pendaftaran kamu berhasil dikirim!\n"
        "Silakan tunggu persetujuan dari admin. Kamu akan mendapat notifikasi setelah disetujui."
    )
    return ConversationHandler.END


# ── Tombol approval pendaftaran sales (admin) ──────────
async def cb_approval_user(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tg = update.effective_user

    db = SessionLocal()
    try:
        if not crud.is_admin(db, str(tg.id)):
            await query.edit_message_text("❌ Akses ditolak.")
            return

        aksi, user_id = query.data.rsplit("_", 1)
        target = crud.get_user_by_id(db, int(user_id))
        if not target:
            await query.edit_message_text("❌ User tidak ditemukan.")
            return

        tombol_sales = None
        if aksi == "approve_user":
            crud.set_status_user(db, target.id, "approved")
            await query.edit_message_text(
                f"✅ Pendaftaran *{target.nama}* telah disetujui.",
                parse_mode=ParseMode.MARKDOWN,
            )
            pesan_sales = "✅ Pendaftaran kamu sebagai Sales telah disetujui admin!"
            tombol_sales = InlineKeyboardMarkup([
                [InlineKeyboardButton("📝 Buat Laporan", callback_data="mulai_laporan")]
            ])
        else:
            crud.set_status_user(db, target.id, "rejected")
            await query.edit_message_text(
                f"❌ Pendaftaran *{target.nama}* ditolak.",
                parse_mode=ParseMode.MARKDOWN,
            )
            pesan_sales = (
                "❌ Pendaftaran kamu sebagai Sales ditolak oleh admin.\n"
                "Hubungi admin untuk informasi lebih lanjut."
            )

        try:
            await ctx.bot.send_message(chat_id=target.telegram_id, text=pesan_sales, reply_markup=tombol_sales)
        except Exception as e:
            print(f"[NOTIF ERROR] Gagal kirim ke sales {target.telegram_id}: {e}")
    finally:
        db.close()


# ── /laporan ───────────────────────────────────────────
async def cmd_laporan(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    tg = update.effective_user
    db = SessionLocal()
    try:
        user = crud.get_user(db, str(tg.id))
    finally:
        db.close()

    if user and user.role == "admin":
        await update.message.reply_text(
            "Kamu sedang login sebagai Admin.\n"
            "Ketik /logout dulu untuk input laporan sebagai Sales."
        )
        return ConversationHandler.END

    if not user or user.status != "approved":
        await update.message.reply_text(
            "❌ Kamu belum terdaftar/disetujui sebagai Sales.\n"
            "Ketik /start lalu pilih Sales untuk mendaftar terlebih dahulu."
        )
        return ConversationHandler.END

    await update.message.reply_text(
        "*Masukkan nama kamu:*",
        parse_mode=ParseMode.MARKDOWN,
    )
    return TUNGGU_NAMA_SALES


# ── Terima nama sales ──────────────────────────────────
async def terima_nama_sales(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["nama_sales"] = update.message.text.strip()
    await update.message.reply_text(
        "*Masukkan nama instansi / toko / usaha:*",
        parse_mode=ParseMode.MARKDOWN,
    )
    return TUNGGU_CUSTOMER


# ── Terima nama customer/instansi ──────────────────────
async def terima_customer(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["customer"] = update.message.text.strip()
    await update.message.reply_text(
        "*Masukkan No Internet* (ID Pelanggan ISP):\n"
        "_Contoh: ISP-00123_",
        parse_mode=ParseMode.MARKDOWN,
    )
    return TUNGGU_NO_INTERNET


# ── Terima no internet ─────────────────────────────────
async def terima_no_internet(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["no_internet"] = update.message.text.strip()
    tombol = [
        [InlineKeyboardButton("⬆️ Upgrade",   callback_data="tipe_upgrade")],
        [InlineKeyboardButton("⬇️ Downgrade", callback_data="tipe_downgrade")],
        [InlineKeyboardButton("⚠️ Keluhan",   callback_data="tipe_keluhan")],
        [InlineKeyboardButton("🔌 Cabutan",   callback_data="tipe_cabutan")],
    ]
    await update.message.reply_text(
        "Pilih tipe laporan:",
        reply_markup=InlineKeyboardMarkup(tombol),
    )
    return TUNGGU_GANGUAN


# ── Kembali ke pilih tipe ──────────────────────────────
async def cb_back_tipe(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tombol = [
        [InlineKeyboardButton("⬆️ Upgrade",   callback_data="tipe_upgrade")],
        [InlineKeyboardButton("⬇️ Downgrade", callback_data="tipe_downgrade")],
        [InlineKeyboardButton("⚠️ Keluhan",   callback_data="tipe_keluhan")],
        [InlineKeyboardButton("🔌 Cabutan",   callback_data="tipe_cabutan")],
    ]
    await query.edit_message_text(
        "Pilih tipe laporan:",
        reply_markup=InlineKeyboardMarkup(tombol),
    )
    return TUNGGU_GANGUAN


# ── Pilih tipe laporan ─────────────────────────────────
async def cb_pilih_tipe(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tipe = query.data.replace("tipe_", "")
    ctx.user_data["tipe"] = tipe

    if tipe == "upgrade":
        teks = (
            "Tipe: Upgrade\n\n"
            "Masukkan detail paket + harga tujuan:\n"
            "Contoh: HSI Bisnis 50Mbps Rp 335.000"
        )
        tombol = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Kembali", callback_data="back_tipe")]
        ])
        try:
            await query.edit_message_text(teks, reply_markup=tombol)
        except Exception:
            await query.message.reply_text(teks, reply_markup=tombol)
        return TUNGGU_PAKET

    elif tipe == "downgrade":
        teks = (
            "Tipe: Downgrade\n\n"
            "Masukkan detail paket + harga tujuan:\n"
            "Contoh: HSI Bisnis 20Mbps Rp 175.000"
        )
        tombol = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Kembali", callback_data="back_tipe")]
        ])
        try:
            await query.edit_message_text(teks, reply_markup=tombol)
        except Exception:
            await query.message.reply_text(teks, reply_markup=tombol)
        return TUNGGU_PAKET

    elif tipe == "keluhan":
        teks = (
            "Tipe: Keluhan\n\n"
            "Masukkan Alasan Keluhan:\n"
            "Contoh: Internet Lambat / Tidak Bisa Browsing"
        )
        tombol = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Kembali", callback_data="back_tipe")]
        ])
        try:
            await query.edit_message_text(teks, reply_markup=tombol)
        except Exception:
            await query.message.reply_text(teks, reply_markup=tombol)
        return TUNGGU_GANGUAN

    else:  # cabutan
        teks = (
            "Tipe: Cabutan\n\n"
            "Masukkan Alasan Cabutan:\n"
            "Contoh: Pindah Domisili / Efisiensi Anggaran"
        )
        tombol = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Kembali", callback_data="back_tipe")]
        ])
        try:
            await query.edit_message_text(teks, reply_markup=tombol)
        except Exception:
            await query.message.reply_text(teks, reply_markup=tombol)
        return TUNGGU_GANGUAN


# ── Terima paket ───────────────────────────────────────
async def terima_paket(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["paket"] = update.message.text.strip()
    tipe = ctx.user_data.get("tipe", "")
    if tipe == "upgrade":
        await update.message.reply_text(
            "Masukkan Alasan Upgrade:\n"
            "Contoh: Kebutuhan bandwidth meningkat",
        )
    else:
        await update.message.reply_text(
            "Masukkan Alasan Downgrade:\n"
            "Contoh: Efisiensi biaya operasional",
        )
    return TUNGGU_ALASAN


# ── Terima alasan (upgrade/downgrade) ─────────────────
async def terima_alasan(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["alasan"] = update.message.text.strip()

    if ctx.user_data.get("tipe") == "upgrade":
        await update.message.reply_text("📷 Masukkan bukti usaha (kirim foto/gambar):")
        return TUNGGU_BUKTI_USAHA

    teks, tombol = tampil_review(ctx.user_data)
    await kirim_review(update, ctx, teks, tombol)
    return TUNGGU_KONFIRMASI


# ── Terima bukti usaha (foto, khusus upgrade) ─────────
async def terima_bukti_usaha(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    foto = update.message.photo
    if not foto:
        await update.message.reply_text(
            "❌ Mohon kirim foto/gambar sebagai bukti usaha."
        )
        return TUNGGU_BUKTI_USAHA

    ctx.user_data["bukti_usaha"] = foto[-1].file_id
    teks, tombol = tampil_review(ctx.user_data)
    await kirim_review(update, ctx, teks, tombol)
    return TUNGGU_KONFIRMASI


# ── Terima gangguan (keluhan/cabutan) ─────────────────
async def terima_ganguan(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["ganguan"] = update.message.text.strip()
    teks, tombol = tampil_review(ctx.user_data)
    await kirim_review(update, ctx, teks, tombol)
    return TUNGGU_KONFIRMASI


# ── Konfirmasi review ──────────────────────────────────
async def cb_konfirmasi(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    pilihan = query.data

    if pilihan == "submit_laporan":
        data = ctx.user_data.copy()
        data["sales"] = data.get("nama_sales")
        await kirim_laporan_ke_grup(ctx, data)
        await edit_pesan_review(
            query,
            "✅ Laporan berhasil dikirim ke grup.\n"
            "No tiket akan ditambahkan oleh admin via reply di grup.",
        )
        ctx.user_data.clear()
        return ConversationHandler.END

    if pilihan == "hapus_laporan":
        ctx.user_data.clear()
        await edit_pesan_review(query, "🗑️ Laporan dibatalkan.")
        return ConversationHandler.END

    pesan_edit = {
        "edit_sales":       ("nama_sales",   "*Masukkan nama sales baru:*"),
        "edit_customer":    ("customer",     "*Masukkan nama instansi/toko/usaha baru:*"),
        "edit_no_internet": ("no_internet",  "*Masukkan No Internet baru:*\n_Contoh: ISP-00123_"),
        "edit_paket":       ("paket",        "*Masukkan detail paket baru:*"),
        "edit_alasan":      ("alasan",       "*Masukkan alasan baru:*"),
    }

    if pilihan in pesan_edit:
        field, teks_prompt = pesan_edit[pilihan]
        ctx.user_data["_edit_field"] = field
        await edit_pesan_review(query, teks_prompt, parse_mode=ParseMode.MARKDOWN)
        return TUNGGU_EDIT

    return TUNGGU_KONFIRMASI


# ── Terima hasil edit ──────────────────────────────────
async def terima_edit(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    field = ctx.user_data.pop("_edit_field", None)
    if field:
        ctx.user_data[field] = update.message.text.strip()
    teks, tombol = tampil_review(ctx.user_data)
    await kirim_review(update, ctx, teks, tombol)
    return TUNGGU_KONFIRMASI


# ── Menu AI ────────────────────────────────────────────
async def cmd_tanya_ai(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "🤖 Silakan ketik pertanyaan kamu tentang data laporan:\n\n"
        "Contoh pertanyaan:\n"
        "- Berapa total laporan hari ini?\n"
        "- Siapa sales paling aktif minggu ini?\n"
        "- Berapa laporan keluhan bulan ini?\n"
        "- Laporan mana yang belum ada tiketnya?\n"
        "- Berikan excel minggu ini\n"
        "- Berikan pdf bulan ini"
    )
    return TUNGGU_PERTANYAAN_AI


async def terima_pertanyaan_ai(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    pertanyaan = update.message.text.strip()
    pertanyaan_lower = pertanyaan.lower()
    tg = update.effective_user

    db = SessionLocal()
    try:
        if not crud.is_admin(db, str(tg.id)):
            await update.message.reply_text("❌ Akses ditolak.")
            return ConversationHandler.END

        if any(kata in pertanyaan_lower for kata in ["minggu", "7 hari", "seminggu"]):
            data_laporan = crud.get_semua_laporan(db, periode="minggu")
            label_periode = "7 Hari Terakhir"
        elif any(kata in pertanyaan_lower for kata in ["bulan", "bulanan", "bulan ini"]):
            data_laporan = crud.get_semua_laporan(db, periode="bulan")
            label_periode = "Bulan Ini"
        else:
            data_laporan = crud.get_semua_laporan(db)
            label_periode = "Semua"
    finally:
        db.close()

    if any(kata in pertanyaan_lower for kata in ["excel", "xlsx", "spreadsheet"]):
        if not data_laporan:
            await update.message.reply_text(f"Tidak ada data laporan untuk periode {label_periode}.")
            return TUNGGU_PERTANYAAN_AI
        await update.message.reply_text(f"⏳ Membuat file Excel periode {label_periode}, harap tunggu...")
        try:
            filepath = buat_excel(data_laporan, f"Rekap Laporan {label_periode}")
            await ctx.bot.send_document(
                chat_id=tg.id,
                document=open(filepath, "rb"),
                filename=f"rekap_{label_periode.lower().replace(' ', '_')}.xlsx",
                caption=f"📊 Rekap Laporan {label_periode} (Excel)",
            )
        except Exception as e:
            await update.message.reply_text(f"❌ Gagal membuat file: {e}")
        return TUNGGU_PERTANYAAN_AI

    if any(kata in pertanyaan_lower for kata in ["pdf", "cetak", "print"]):
        if not data_laporan:
            await update.message.reply_text(f"Tidak ada data laporan untuk periode {label_periode}.")
            return TUNGGU_PERTANYAAN_AI
        await update.message.reply_text(f"⏳ Membuat file PDF periode {label_periode}, harap tunggu...")
        try:
            filepath = buat_pdf(data_laporan, f"Rekap Laporan {label_periode}")
            await ctx.bot.send_document(
                chat_id=tg.id,
                document=open(filepath, "rb"),
                filename=f"rekap_{label_periode.lower().replace(' ', '_')}.pdf",
                caption=f"📄 Rekap Laporan {label_periode} (PDF)",
            )
        except Exception as e:
            await update.message.reply_text(f"❌ Gagal membuat file: {e}")
        return TUNGGU_PERTANYAAN_AI

    await update.message.reply_text("🤖 Sedang menganalisis data, harap tunggu...")
    try:
        konteks = format_data_untuk_ai(data_laporan)
        jawaban = tanya_ai(pertanyaan, konteks)
    except Exception as e:
        jawaban = f"Gagal menghubungi AI: {e}"

    tombol = [
        [InlineKeyboardButton("🤖 Tanya lagi",  callback_data="tanya_ai")],
        [InlineKeyboardButton("⬅️ Menu Admin",  callback_data="menu_admin")],
        [InlineKeyboardButton("🚪 Logout",       callback_data="logout_admin")],
    ]
    await update.message.reply_text(
        f"🤖 Jawaban AI ({label_periode}):\n\n{jawaban}",
        reply_markup=InlineKeyboardMarkup(tombol),
    )
    return TUNGGU_PERTANYAAN_AI


# ── Menu rekap admin ───────────────────────────────────
async def cb_rekap(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    tg = update.effective_user
    db = SessionLocal()
    try:
        if not crud.is_admin(db, str(tg.id)):
            await query.edit_message_text("❌ Akses ditolak. Ketik /start untuk login sebagai admin.")
            return
        pilihan = query.data
    finally:
        db.close()

    tombol_logout = InlineKeyboardButton("🚪 Logout", callback_data="logout_admin")

    if pilihan in ("rekap_semua", "rekap_minggu", "rekap_bulan"):
        periode = pilihan.replace("rekap_", "")
        tombol = [
            [InlineKeyboardButton("⬇️ Excel", callback_data=f"export_excel_{periode}"),
             InlineKeyboardButton("⬇️ PDF",   callback_data=f"export_pdf_{periode}")],
            [InlineKeyboardButton("⬅️ Kembali", callback_data="menu_admin")],
            [tombol_logout],
        ]
        label = {"semua": "Semua", "minggu": "7 Hari Terakhir", "bulan": "Bulan Ini"}[periode]
        await query.edit_message_text(
            f"Pilih format untuk Rekap {label}:",
            reply_markup=InlineKeyboardMarkup(tombol),
        )
        return

    if pilihan == "menu_admin":
        tombol = [
            [InlineKeyboardButton("📋 Semua",   callback_data="rekap_semua"),
             InlineKeyboardButton("🗓️ Minggu", callback_data="rekap_minggu"),
             InlineKeyboardButton("📅 Bulan",  callback_data="rekap_bulan")],
            [InlineKeyboardButton("⏳ Belum ada tiket", callback_data="rekap_pending")],
            [InlineKeyboardButton("✅ Sudah ada tiket", callback_data="rekap_done")],
            [InlineKeyboardButton("🤖 Tanya AI",        callback_data="tanya_ai")],
            [tombol_logout],
        ]
        await query.edit_message_text(
            "Pilih menu:",
            reply_markup=InlineKeyboardMarkup(tombol),
        )
        return

    if pilihan.startswith("export_excel_") or pilihan.startswith("export_pdf_"):
        format_file = "excel" if pilihan.startswith("export_excel_") else "pdf"
        periode = pilihan.replace(f"export_{format_file}_", "")

        db = SessionLocal()
        try:
            if periode == "semua":
                data  = crud.get_semua_laporan(db)
                judul = "Rekap Semua Laporan"
            elif periode == "minggu":
                data  = crud.get_semua_laporan(db, periode="minggu")
                judul = "Rekap 7 Hari Terakhir"
            else:
                data  = crud.get_semua_laporan(db, periode="bulan")
                judul = "Rekap Bulan Ini"
        finally:
            db.close()

        if not data:
            await query.edit_message_text("Tidak ada data untuk periode ini.")
            return

        await query.edit_message_text("⏳ Sedang membuat file, harap tunggu...")
        try:
            if format_file == "excel":
                filepath = buat_excel(data, judul)
                await ctx.bot.send_document(
                    chat_id=tg.id,
                    document=open(filepath, "rb"),
                    filename=f"rekap_{periode}.xlsx",
                    caption=f"📊 {judul} (Excel)",
                )
            else:
                filepath = buat_pdf(data, judul)
                await ctx.bot.send_document(
                    chat_id=tg.id,
                    document=open(filepath, "rb"),
                    filename=f"rekap_{periode}.pdf",
                    caption=f"📄 {judul} (PDF)",
                )
        except Exception as e:
            await ctx.bot.send_message(chat_id=tg.id, text=f"❌ Gagal membuat file: {e}")
        return

    db = SessionLocal()
    try:
        if pilihan == "rekap_pending":
            data  = crud.get_semua_laporan(db, status="pending")
            judul = "⏳ Laporan Belum Ada Tiket"
        else:
            data  = crud.get_semua_laporan(db, status="done")
            judul = "✅ Laporan Sudah Ada Tiket"
    finally:
        db.close()

    if not data:
        await query.edit_message_text("Tidak ada data.")
        return

    baris = [f"*{judul}* ({len(data)} laporan)\n━━━━━━━━━━━━━━━"]
    for l in data[:20]:
        tiket = l.no_tiket or "_(belum ada)_"
        nilai = l.alasan or l.ganguan or "-"
        baris.append(
            f"\n*{l.tipe.upper()}* | {l.customer}\n"
            f"Sales: {l.sales} | Tiket: {tiket}\n"
            f"Alasan: {nilai}\n"
            f"Waktu: {l.waktu.strftime('%d/%m/%Y %H:%M')}"
        )
    if len(data) > 20:
        baris.append(f"\n_...dan {len(data)-20} laporan lainnya_")

    tombol = [
        [InlineKeyboardButton("⬅️ Kembali", callback_data="menu_admin")],
        [tombol_logout],
    ]
    await query.edit_message_text(
        "\n".join(baris),
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(tombol),
    )


# ── Reply admin di grup ────────────────────────────────
async def handle_reply_grup(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg or not msg.reply_to_message:
        return

    tg = update.effective_user
    replied_id = msg.reply_to_message.message_id
    teks_reply = msg.text or ""

    db = SessionLocal()
    try:
        if not crud.is_admin(db, str(tg.id)):
            return
        no_tiket = parse_no_tiket(teks_reply)
        if not no_tiket:
            return
        laporan = crud.update_no_tiket(db, replied_id, no_tiket)
        if laporan:
            update_baris_tiket(no_tiket)
    finally:
        db.close()

    if laporan:
        await msg.reply_text(
            f"✅ No tiket *{no_tiket}* berhasil disimpan ke database.",
            parse_mode=ParseMode.MARKDOWN,
        )
    else:
        await msg.reply_text("❌ Laporan tidak ditemukan di database untuk pesan ini.")


# ── Auto start untuk user baru ─────────────────────────
async def handle_new_member(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    tg = update.effective_user
    db = SessionLocal()
    try:
        user = crud.get_user(db, str(tg.id))
        username = (tg.username or "").lower()
        daftar_admin = [u.strip().lower() for u in settings.ADMIN_USERNAMES.split(",")]

        if not user:
            if username in daftar_admin:
                crud.buat_user(db, telegram_id=str(tg.id),
                               username=tg.username or "",
                               nama=tg.full_name, role="admin", status="approved")
                await update.message.reply_text(
                    f"Halo *{tg.full_name}*! Kamu terdaftar sebagai admin.\n"
                    f"Ketik /start untuk login ke menu admin.",
                    parse_mode=ParseMode.MARKDOWN,
                )
                await kirim_pending_approval(ctx, db, str(tg.id))
            else:
                return await cmd_start(update, ctx)
        else:
            if username in daftar_admin and user.role != "admin":
                user.role = "admin"
                user.username = tg.username or ""
                user.status = "approved"
                user.aktif = 1
                db.commit()
                await kirim_pending_approval(ctx, db, str(tg.id))
    finally:
        db.close()
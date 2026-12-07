from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
)
from core.config import settings
from database.db import init_db
from bot.handlers import (
    cmd_start,
    cmd_logout,
    cmd_getid,
    cmd_laporan,
    cb_pilih_role,
    cb_mulai_laporan,
    cb_pilih_tipe,
    cb_back_tipe,
    cb_rekap,
    cb_logout_tombol,
    cb_konfirmasi,
    cb_approval_user,
    cmd_tanya_ai,
    terima_nama_sales,
    terima_nama_daftar,
    terima_password_admin,
    terima_customer,
    terima_no_internet,
    terima_paket,
    terima_alasan,
    terima_bukti_usaha,
    terima_ganguan,
    terima_edit,
    terima_pertanyaan_ai,
    handle_reply_grup,
    handle_new_member,
    TUNGGU_ROLE,
    TUNGGU_NAMA_SALES,
    TUNGGU_CUSTOMER,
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
)


def main():
    init_db()
    app = (
        ApplicationBuilder()
        .token(settings.BOT_TOKEN)
        .connect_timeout(30)
        .read_timeout(30)
        .write_timeout(30)
        .pool_timeout(30)
        .build()
    )

    # Satu ConversationHandler menyatu untuk /start (pilih role), daftar sales,
    # login admin, sampai isi laporan -- supaya klik "Sales" saat sudah
    # terdaftar bisa langsung lanjut isi laporan tanpa ganti percakapan.
    conv_utama = ConversationHandler(
        entry_points=[
            CommandHandler("start", cmd_start),
            CommandHandler("laporan", cmd_laporan),
            CommandHandler("logout", cmd_logout),
            CallbackQueryHandler(cb_pilih_role, pattern="^role_"),
            CallbackQueryHandler(cb_mulai_laporan, pattern="^mulai_laporan$"),
        ],
        states={
            TUNGGU_ROLE: [
                CallbackQueryHandler(cb_pilih_role, pattern="^role_"),
                CallbackQueryHandler(cb_mulai_laporan, pattern="^mulai_laporan$"),
            ],
            TUNGGU_ADMIN_PASSWORD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, terima_password_admin),
            ],
            TUNGGU_NAMA_DAFTAR: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, terima_nama_daftar),
            ],
            TUNGGU_NAMA_SALES: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, terima_nama_sales),
            ],
            TUNGGU_CUSTOMER: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, terima_customer),
            ],
            TUNGGU_NO_INTERNET: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, terima_no_internet),
            ],
            TUNGGU_GANGUAN: [
                CallbackQueryHandler(cb_pilih_tipe, pattern="^tipe_"),
                CallbackQueryHandler(cb_back_tipe, pattern="^back_tipe$"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, terima_ganguan),
            ],
            TUNGGU_PAKET: [
                CallbackQueryHandler(cb_back_tipe, pattern="^back_tipe$"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, terima_paket),
            ],
            TUNGGU_ALASAN: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, terima_alasan),
            ],
            TUNGGU_BUKTI_USAHA: [
                MessageHandler(filters.PHOTO | (filters.TEXT & ~filters.COMMAND), terima_bukti_usaha),
            ],
            TUNGGU_KONFIRMASI: [
                CallbackQueryHandler(cb_konfirmasi, pattern="^(submit_laporan|hapus_laporan|edit_)"),
            ],
            TUNGGU_EDIT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, terima_edit),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(lambda u, c: None, pattern="^batal$"),
            CommandHandler("start", cmd_start),
            CommandHandler("logout", cmd_logout),
        ],
        per_message=False,
    )

    conv_ai = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(cmd_tanya_ai, pattern="^tanya_ai$"),
        ],
        states={
            TUNGGU_PERTANYAAN_AI: [
                CallbackQueryHandler(cmd_tanya_ai, pattern="^tanya_ai$"),
                CallbackQueryHandler(cb_rekap, pattern="^menu_admin$"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, terima_pertanyaan_ai),
            ],
        },
        fallbacks=[
            CommandHandler("start", cmd_start),
        ],
        per_message=False,
    )

    app.add_handler(conv_utama)
    app.add_handler(conv_ai)
    app.add_handler(CommandHandler("getid", cmd_getid))
    app.add_handler(CallbackQueryHandler(cb_rekap, pattern="^rekap_"))
    app.add_handler(CallbackQueryHandler(cb_rekap, pattern="^export_"))
    app.add_handler(CallbackQueryHandler(cb_rekap, pattern="^menu_"))
    app.add_handler(CallbackQueryHandler(cb_logout_tombol, pattern="^logout_admin$"))
    app.add_handler(CallbackQueryHandler(cb_approval_user, pattern="^(approve_user_|reject_user_)"))
    app.add_handler(MessageHandler(
        filters.ChatType.PRIVATE & filters.TEXT & ~filters.COMMAND,
        handle_new_member,
    ))
    app.add_handler(MessageHandler(
        filters.Chat(int(settings.GROUP_ID)) & filters.REPLY & filters.TEXT,
        handle_reply_grup,
    ))

    print("Bot berjalan...")
    app.run_polling()


if __name__ == "__main__":
    main()
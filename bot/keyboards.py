from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def keyboard_pop_uup() -> InlineKeyboardMarkup:
    tombol = [
        [InlineKeyboardButton("Upgrade",   callback_data="tipe_upgrade")],
        [InlineKeyboardButton("Downgrade", callback_data="tipe_downgrade")],
        [InlineKeyboardButton("Keluhan",   callback_data="tipe_keluhan")],
    ]
    return InlineKeyboardMarkup(tombol)


def keyboard_batal() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Batal", callback_data="batal")]
    ])
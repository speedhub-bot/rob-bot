import logging

from pyrogram import Client, filters
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from rob_bot.database import load_user, process_referral, save_user

logger = logging.getLogger(__name__)

MAIN_MENU_KEYBOARD = InlineKeyboardMarkup([
    [
        InlineKeyboardButton("Cookie Check", callback_data="cookie_check"),
        InlineKeyboardButton("Game Check", callback_data="game_check"),
    ],
    [
        InlineKeyboardButton("Valid Checker", callback_data="valid_checker"),
        InlineKeyboardButton("Cookie Refresh", callback_data="cookie_refresh"),
    ],
    [
        InlineKeyboardButton("Cookie Sorter", callback_data="cookie_sorter"),
        InlineKeyboardButton("Cookie Splitter", callback_data="cookie_splitter"),
    ],
    [
        InlineKeyboardButton("Proxy Tools", callback_data="proxy_tools"),
        InlineKeyboardButton("Transaction Check", callback_data="transaction_check"),
    ],
    [
        InlineKeyboardButton("Profile", callback_data="profile"),
        InlineKeyboardButton("VIP", callback_data="vip_menu"),
    ],
    [
        InlineKeyboardButton("Settings", callback_data="settings"),
        InlineKeyboardButton("Help", callback_data="help"),
    ],
])

WELCOME_TEXT = """**Welcome to Rob Bot!**

A powerful Roblox cookie management bot with comprehensive checking, sorting, refreshing, and analysis tools.

**Features:**
- Full Cookie Checker (40+ data points)
- Game-Specific Checks (30+ games)
- Cookie Validator / Refresher
- Cookie Sorter / Splitter
- Proxy Checker & Manager
- Transaction Analysis
- VIP System & Referrals

Select an option below to get started:"""


def register_start_handlers(app: Client) -> None:

    @app.on_message(filters.command("start") & filters.private)
    async def start_handler(client: Client, message: Message) -> None:
        user_id = message.from_user.id
        user = load_user(user_id)
        user["username"] = message.from_user.username or ""
        save_user(user_id, user)

        args = message.text.split()
        if len(args) > 1 and args[1].startswith("ref_"):
            try:
                referrer_id = int(args[1].replace("ref_", ""))
                if process_referral(referrer_id, user_id):
                    await message.reply("Referral applied! Your referrer got bonus checks.")
            except ValueError:
                pass

        await message.reply(
            WELCOME_TEXT,
            reply_markup=MAIN_MENU_KEYBOARD,
        )

    @app.on_message(filters.command("menu") & filters.private)
    async def menu_handler(client: Client, message: Message) -> None:
        await message.reply(
            "**Main Menu**\nSelect an option:",
            reply_markup=MAIN_MENU_KEYBOARD,
        )

    @app.on_callback_query(filters.regex("^main_menu$"))
    async def main_menu_callback(client: Client, callback: CallbackQuery) -> None:
        await callback.message.edit_text(
            "**Main Menu**\nSelect an option:",
            reply_markup=MAIN_MENU_KEYBOARD,
        )

    @app.on_callback_query(filters.regex("^help$"))
    async def help_callback(client: Client, callback: CallbackQuery) -> None:
        help_text = (
            "**Rob Bot Help**\n\n"
            "**Commands:**\n"
            "/start - Start the bot\n"
            "/menu - Main menu\n"
            "/ref - Get your referral link\n"
            "/profile - View your profile\n\n"
            "**Cookie Check** - Full account analysis with 40+ data points\n"
            "**Game Check** - Check game-specific badges & gamepasses\n"
            "**Valid Checker** - Quick cookie validation\n"
            "**Cookie Refresh** - Refresh cookies to get new ones\n"
            "**Cookie Sorter** - Merge files & remove duplicates\n"
            "**Cookie Splitter** - Split cookies into smaller files\n"
            "**Proxy Tools** - Check and manage proxies\n"
            "**Transaction Check** - Analyze account transactions\n\n"
            "**Tips:**\n"
            "- Upload .txt files with cookies\n"
            "- VIP users get unlimited checks & priority\n"
            "- Refer friends for bonus checks!"
        )
        await callback.message.edit_text(
            help_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Back to Menu", callback_data="main_menu")]
            ]),
        )

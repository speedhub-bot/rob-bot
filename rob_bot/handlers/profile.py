import logging

from pyrogram import Client, filters
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from rob_bot.config import CHECK_PARAMS_DEFAULT, FREE_DAILY_CHECKS, SUPPORTED_GAMES
from rob_bot.database import load_user, save_user
from rob_bot.plugins.vip import check_vip_status, create_crypto_invoice, get_vip_info_text
from rob_bot.utils.helpers import time_ago

logger = logging.getLogger(__name__)


def register_profile_handlers(app: Client) -> None:

    @app.on_callback_query(filters.regex("^profile$"))
    async def profile_menu(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        user = load_user(user_id)
        vip_status = await check_vip_status(user_id)

        daily_left = FREE_DAILY_CHECKS - user.get("daily_checks_used", 0)
        if daily_left < 0:
            daily_left = 0

        text = (
            f"**Your Profile**\n\n"
            f"User ID: `{user_id}`\n"
            f"Username: @{user.get('username', 'N/A')}\n"
            f"Registered: {time_ago(user.get('registration_date', ''))}\n"
            f"Last Active: {time_ago(user.get('last_activity', ''))}\n\n"
            f"**Stats:**\n"
            f"Total Checks: {user.get('total_checks', 0)}\n"
            f"Valid Cookies: {user.get('valid_cookies_found', 0)}\n"
            f"Invalid Cookies: {user.get('invalid_cookies_found', 0)}\n\n"
            f"**Limits:**\n"
            f"Daily Checks Left: {daily_left}/{FREE_DAILY_CHECKS}\n"
            f"Bonus Checks: {user.get('bonus_checks', 0)}\n\n"
            f"**VIP:** {'Active' if vip_status['is_vip'] else 'Inactive'}\n"
            f"**Referrals:** {user.get('referral_count', 0)}\n"
            f"**Referral Code:** `{user.get('referral_code', 'N/A')}`"
        )

        await callback.message.edit_text(
            text,
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("Settings", callback_data="settings"),
                    InlineKeyboardButton("Referral", callback_data="referral"),
                ],
                [InlineKeyboardButton("Back to Menu", callback_data="main_menu")],
            ]),
        )

    @app.on_message(filters.command("profile") & filters.private)
    async def profile_command(client: Client, message: Message) -> None:
        user_id = message.from_user.id
        user = load_user(user_id)
        vip_status = await check_vip_status(user_id)

        daily_left = FREE_DAILY_CHECKS - user.get("daily_checks_used", 0)
        if daily_left < 0:
            daily_left = 0

        await message.reply(
            f"**Your Profile**\n\n"
            f"Total Checks: {user.get('total_checks', 0)}\n"
            f"Valid: {user.get('valid_cookies_found', 0)} | Invalid: {user.get('invalid_cookies_found', 0)}\n"
            f"Daily Left: {daily_left} | Bonus: {user.get('bonus_checks', 0)}\n"
            f"VIP: {'Active' if vip_status['is_vip'] else 'Inactive'}\n"
            f"Referrals: {user.get('referral_count', 0)}"
        )

    @app.on_message(filters.command("ref") & filters.private)
    async def ref_command(client: Client, message: Message) -> None:
        user_id = message.from_user.id
        user = load_user(user_id)
        bot_info = await client.get_me()
        ref_link = f"https://t.me/{bot_info.username}?start=ref_{user_id}"
        await message.reply(
            f"**Referral Program**\n\n"
            f"Your referral link: {ref_link}\n"
            f"Your referral code: `{user.get('referral_code', 'N/A')}`\n\n"
            f"Referrals: {user.get('referral_count', 0)}\n"
            f"Bonus Checks Earned: {user.get('referral_count', 0) * 3}\n\n"
            f"Share your link to get 3 bonus checks per referral!"
        )

    @app.on_callback_query(filters.regex("^referral$"))
    async def referral_callback(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        user = load_user(user_id)
        bot_info = await client.get_me()
        ref_link = f"https://t.me/{bot_info.username}?start=ref_{user_id}"
        await callback.message.edit_text(
            f"**Referral Program**\n\n"
            f"Your link: {ref_link}\n\n"
            f"Referrals: {user.get('referral_count', 0)}\n"
            f"Bonus Checks: {user.get('bonus_checks', 0)}\n\n"
            f"Each referral = 3 bonus checks!",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Back to Profile", callback_data="profile")]
            ]),
        )

    # --- VIP Menu ---
    @app.on_callback_query(filters.regex("^vip_menu$"))
    async def vip_menu(client: Client, callback: CallbackQuery) -> None:
        vip_status = await check_vip_status(callback.from_user.id)
        text = get_vip_info_text()
        if vip_status["is_vip"]:
            text += f"\n\n**Your VIP expires:** {vip_status['vip_expires']}"

        await callback.message.edit_text(
            text,
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("Buy with Stars", callback_data="vip_stars"),
                    InlineKeyboardButton("Buy with Crypto", callback_data="vip_crypto"),
                ],
                [InlineKeyboardButton("Back to Menu", callback_data="main_menu")],
            ]),
        )

    @app.on_callback_query(filters.regex("^vip_stars$"))
    async def vip_stars(client: Client, callback: CallbackQuery) -> None:
        await callback.message.edit_text(
            "**Buy VIP with Telegram Stars**\n\n"
            "To purchase VIP, send a Telegram Stars payment.\n"
            "Contact an admin to process your payment.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Back to VIP", callback_data="vip_menu")]
            ]),
        )

    @app.on_callback_query(filters.regex("^vip_crypto$"))
    async def vip_crypto(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        invoice_url = await create_crypto_invoice(user_id)
        if invoice_url:
            await callback.message.edit_text(
                "**Buy VIP with Crypto**\n\n"
                f"Pay via CryptoBot: {invoice_url}\n\n"
                "After payment, VIP will be activated automatically.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("Pay Now", url=invoice_url)],
                    [InlineKeyboardButton("Back to VIP", callback_data="vip_menu")],
                ]),
            )
        else:
            await callback.message.edit_text(
                "Crypto payments are currently unavailable.\n"
                "Please contact an admin.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("Back to VIP", callback_data="vip_menu")]
                ]),
            )

    # --- Settings ---
    @app.on_callback_query(filters.regex("^settings$"))
    async def settings_menu(client: Client, callback: CallbackQuery) -> None:
        await callback.message.edit_text(
            "**Settings**\n\nConfigure your check parameters and output format.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("Check Params", callback_data="settings_params"),
                    InlineKeyboardButton("Output Format", callback_data="settings_output"),
                ],
                [
                    InlineKeyboardButton("Game Settings", callback_data="settings_games"),
                ],
                [InlineKeyboardButton("Back to Menu", callback_data="main_menu")],
            ]),
        )

    @app.on_callback_query(filters.regex("^settings_params$"))
    async def settings_params(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        user = load_user(user_id)
        params = user.get("check_params", CHECK_PARAMS_DEFAULT.copy())

        buttons = []
        row: list[InlineKeyboardButton] = []
        for key, value in sorted(params.items()):
            icon = "+" if value else "-"
            row.append(
                InlineKeyboardButton(
                    f"{icon} {key}", callback_data=f"toggle_param_{key}"
                )
            )
            if len(row) == 2:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)

        buttons.append([
            InlineKeyboardButton("Enable All", callback_data="params_all_on"),
            InlineKeyboardButton("Disable All", callback_data="params_all_off"),
        ])
        buttons.append([InlineKeyboardButton("Back", callback_data="settings")])

        await callback.message.edit_text(
            "**Check Parameters**\n\n"
            "Toggle which data points to check.\n"
            "`+` = enabled, `-` = disabled",
            reply_markup=InlineKeyboardMarkup(buttons),
        )

    @app.on_callback_query(filters.regex(r"^toggle_param_(.+)$"))
    async def toggle_param(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        param = callback.data.replace("toggle_param_", "")
        user = load_user(user_id)
        params = user.get("check_params", CHECK_PARAMS_DEFAULT.copy())
        params[param] = not params.get(param, True)
        user["check_params"] = params
        save_user(user_id, user)
        await callback.answer(f"{param}: {'enabled' if params[param] else 'disabled'}")

        buttons = []
        row = []
        for key, value in sorted(params.items()):
            icon = "+" if value else "-"
            row.append(
                InlineKeyboardButton(
                    f"{icon} {key}", callback_data=f"toggle_param_{key}"
                )
            )
            if len(row) == 2:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)
        buttons.append([
            InlineKeyboardButton("Enable All", callback_data="params_all_on"),
            InlineKeyboardButton("Disable All", callback_data="params_all_off"),
        ])
        buttons.append([InlineKeyboardButton("Back", callback_data="settings")])
        await callback.message.edit_reply_markup(InlineKeyboardMarkup(buttons))

    @app.on_callback_query(filters.regex("^params_all_on$"))
    async def params_all_on(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        user = load_user(user_id)
        params = {k: True for k in CHECK_PARAMS_DEFAULT}
        user["check_params"] = params
        save_user(user_id, user)
        await callback.answer("All parameters enabled!")
        await settings_params(client, callback)

    @app.on_callback_query(filters.regex("^params_all_off$"))
    async def params_all_off(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        user = load_user(user_id)
        params = {k: False for k in CHECK_PARAMS_DEFAULT}
        user["check_params"] = params
        save_user(user_id, user)
        await callback.answer("All parameters disabled!")
        await settings_params(client, callback)

    @app.on_callback_query(filters.regex("^settings_output$"))
    async def settings_output(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        user = load_user(user_id)
        output = user.get("output_format", {"txt": True, "zip": False})

        await callback.message.edit_text(
            "**Output Format**\n\n"
            f"TXT: {'Enabled' if output.get('txt') else 'Disabled'}\n"
            f"ZIP: {'Enabled' if output.get('zip') else 'Disabled'}",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        f"{'+ TXT' if output.get('txt') else '- TXT'}",
                        callback_data="toggle_output_txt",
                    ),
                    InlineKeyboardButton(
                        f"{'+ ZIP' if output.get('zip') else '- ZIP'}",
                        callback_data="toggle_output_zip",
                    ),
                ],
                [InlineKeyboardButton("Back", callback_data="settings")],
            ]),
        )

    @app.on_callback_query(filters.regex(r"^toggle_output_(txt|zip)$"))
    async def toggle_output(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        fmt = callback.data.replace("toggle_output_", "")
        user = load_user(user_id)
        output = user.get("output_format", {"txt": True, "zip": False})
        output[fmt] = not output.get(fmt, False)
        if not output.get("txt") and not output.get("zip"):
            output["txt"] = True
        user["output_format"] = output
        save_user(user_id, user)
        await callback.answer(f"{fmt.upper()}: {'enabled' if output[fmt] else 'disabled'}")
        await settings_output(client, callback)

    @app.on_callback_query(filters.regex("^settings_games$"))
    async def settings_games(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        user = load_user(user_id)
        game_settings = user.get("game_settings", {})

        buttons = []
        row = []
        for game_name in sorted(SUPPORTED_GAMES.keys()):
            enabled = game_settings.get(game_name, {}).get("enabled", False)
            icon = "+" if enabled else "-"
            row.append(
                InlineKeyboardButton(
                    f"{icon} {game_name[:15]}",
                    callback_data=f"toggle_game_{game_name}",
                )
            )
            if len(row) == 2:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)
        buttons.append([InlineKeyboardButton("Back", callback_data="settings")])

        await callback.message.edit_text(
            "**Game Settings**\n\nToggle games for game-specific checks:",
            reply_markup=InlineKeyboardMarkup(buttons),
        )

    @app.on_callback_query(filters.regex(r"^toggle_game_(.+)$"))
    async def toggle_game(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        game_name = callback.data.replace("toggle_game_", "")
        user = load_user(user_id)
        game_settings = user.get("game_settings", {})
        game_info = SUPPORTED_GAMES.get(game_name, {})
        current = game_settings.get(game_name, {}).get("enabled", False)
        game_settings[game_name] = {
            "enabled": not current,
            "game_id": game_info.get("game_id", 0),
        }
        user["game_settings"] = game_settings
        save_user(user_id, user)
        await callback.answer(
            f"{game_name}: {'enabled' if not current else 'disabled'}"
        )

    @app.on_callback_query(filters.regex("^noop$"))
    async def noop_callback(client: Client, callback: CallbackQuery) -> None:
        await callback.answer()

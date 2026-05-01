import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from rob_bot.config import (
    CHECK_PARAMS_DEFAULT,
    FREE_DAILY_CHECKS,
    REFERRAL_BONUS_CHECKS,
    USERS_DIR,
)


def _user_file(user_id: int) -> Path:
    return USERS_DIR / f"{user_id}.json"


def _default_user(user_id: int) -> dict[str, Any]:
    return {
        "user_id": user_id,
        "username": "",
        "registration_date": datetime.now(timezone.utc).isoformat(),
        "last_activity": datetime.now(timezone.utc).isoformat(),
        "total_checks": 0,
        "valid_cookies_found": 0,
        "invalid_cookies_found": 0,
        "daily_checks_used": 0,
        "daily_reset": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "is_vip": False,
        "vip_expires": None,
        "is_banned": False,
        "ban_reason": "",
        "referral_code": f"REF{user_id}{int(time.time()) % 10000}",
        "referred_by": None,
        "referral_count": 0,
        "bonus_checks": 0,
        "check_params": CHECK_PARAMS_DEFAULT.copy(),
        "output_format": {"zip": False, "txt": True},
        "game_settings": {},
        "game_gamepasses": {},
        "game_badges": {},
    }


def load_user(user_id: int) -> dict[str, Any]:
    path = _user_file(user_id)
    if path.exists():
        with open(path) as f:
            data = json.load(f)
        for key, val in _default_user(user_id).items():
            data.setdefault(key, val)
        return data
    return _default_user(user_id)


def save_user(user_id: int, data: dict[str, Any]) -> None:
    data["last_activity"] = datetime.now(timezone.utc).isoformat()
    path = _user_file(user_id)
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)


def can_check(user_id: int) -> tuple[bool, str]:
    user = load_user(user_id)
    if user.get("is_banned"):
        return False, f"You are banned. Reason: {user.get('ban_reason', 'N/A')}"

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if user.get("daily_reset") != today:
        user["daily_checks_used"] = 0
        user["daily_reset"] = today
        save_user(user_id, user)

    if user.get("is_vip"):
        return True, "VIP"

    remaining = FREE_DAILY_CHECKS - user.get("daily_checks_used", 0)
    bonus = user.get("bonus_checks", 0)
    if remaining > 0:
        return True, f"{remaining} free checks left today"
    if bonus > 0:
        return True, f"{bonus} bonus checks available"
    return False, "Daily limit reached. Get VIP or refer friends for bonus checks!"


def increment_checks(user_id: int, valid: int = 0, invalid: int = 0) -> None:
    user = load_user(user_id)
    user["total_checks"] = user.get("total_checks", 0) + 1
    user["valid_cookies_found"] = user.get("valid_cookies_found", 0) + valid
    user["invalid_cookies_found"] = user.get("invalid_cookies_found", 0) + invalid
    if not user.get("is_vip"):
        if user.get("bonus_checks", 0) > 0:
            user["bonus_checks"] -= 1
        else:
            user["daily_checks_used"] = user.get("daily_checks_used", 0) + 1
    save_user(user_id, user)


def process_referral(referrer_id: int, new_user_id: int) -> bool:
    referrer = load_user(referrer_id)
    new_user = load_user(new_user_id)
    if new_user.get("referred_by") is not None:
        return False
    if referrer_id == new_user_id:
        return False
    referrer["referral_count"] = referrer.get("referral_count", 0) + 1
    referrer["bonus_checks"] = referrer.get("bonus_checks", 0) + REFERRAL_BONUS_CHECKS
    save_user(referrer_id, referrer)
    new_user["referred_by"] = referrer_id
    save_user(new_user_id, new_user)
    return True


def set_vip(user_id: int, duration_days: int = 30) -> None:
    user = load_user(user_id)
    user["is_vip"] = True
    from datetime import timedelta
    user["vip_expires"] = (
        datetime.now(timezone.utc) + timedelta(days=duration_days)
    ).isoformat()
    save_user(user_id, user)


def ban_user(user_id: int, reason: str = "") -> None:
    user = load_user(user_id)
    user["is_banned"] = True
    user["ban_reason"] = reason
    save_user(user_id, user)


def unban_user(user_id: int) -> None:
    user = load_user(user_id)
    user["is_banned"] = False
    user["ban_reason"] = ""
    save_user(user_id, user)


def get_all_user_ids() -> list[int]:
    ids = []
    for path in USERS_DIR.glob("*.json"):
        try:
            ids.append(int(path.stem))
        except ValueError:
            continue
    return ids


def get_banned_users() -> list[dict[str, Any]]:
    banned = []
    for uid in get_all_user_ids():
        user = load_user(uid)
        if user.get("is_banned"):
            banned.append(user)
    return banned


def get_stats() -> dict[str, Any]:
    user_ids = get_all_user_ids()
    total_users = len(user_ids)
    total_checks = 0
    total_valid = 0
    total_invalid = 0
    vip_count = 0
    banned_count = 0
    for uid in user_ids:
        user = load_user(uid)
        total_checks += user.get("total_checks", 0)
        total_valid += user.get("valid_cookies_found", 0)
        total_invalid += user.get("invalid_cookies_found", 0)
        if user.get("is_vip"):
            vip_count += 1
        if user.get("is_banned"):
            banned_count += 1
    return {
        "total_users": total_users,
        "total_checks": total_checks,
        "total_valid": total_valid,
        "total_invalid": total_invalid,
        "vip_count": vip_count,
        "banned_count": banned_count,
    }

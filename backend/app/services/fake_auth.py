from datetime import datetime
from typing import Optional, Dict, Any, List
import bcrypt

FAKE_USERS: Dict[str, Dict[str, Any]] = {}

def _init_fake_users():
    users = {
        "admin@admin.com": {
            "password": "admin",
            "is_active": True,
            "is_admin": True,
            "allowed_games": ["*"],  # Acesso total
        },
        "user@user.com": {
            "password": "user",
            "is_active": True,
            "is_admin": False,
            "allowed_games": [],  # Acesso irrestrito (lista vazia)
        },
    }
    for email, data in users.items():
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(data["password"].encode("utf-8"), salt).decode("utf-8")
        FAKE_USERS[email.lower().strip()] = {
            "email": email,
            "hashed_password": hashed,
            "is_active": data["is_active"],
            "is_admin": data["is_admin"],
            "created_at": datetime.utcnow().isoformat(),
            "allowed_games": data["allowed_games"],
        }

_init_fake_users()

async def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    return FAKE_USERS.get(email.lower().strip())

async def create_user(email: str, hashed_pw: str) -> Dict[str, Any]:
    email_key = email.lower().strip()
    if email_key in FAKE_USERS:
        raise ValueError("Usuário já existe")
    user = {
        "email": email_key,
        "hashed_password": hashed_pw,
        "is_active": False,
        "is_admin": False,
        "created_at": datetime.utcnow().isoformat(),
        "allowed_games": [],
    }
    FAKE_USERS[email_key] = user
    return user

async def get_all_users() -> List[Dict[str, Any]]:
    return [
        {
            "email": u["email"],
            "is_active": u["is_active"],
            "is_admin": u["is_admin"],
            "created_at": u["created_at"],
            "allowed_games": u.get("allowed_games", []),
        }
        for u in FAKE_USERS.values()
    ]

async def update_user_status(email: str, approved: bool, admin: bool, allowed_games: Optional[List[str]] = None) -> bool:
    email_key = email.lower().strip()
    if email_key not in FAKE_USERS:
        return False
    # Evita remover privilégios do admin padrão do mock
    if email_key == "admin@admin.com" and (not approved or not admin):
        return False
    FAKE_USERS[email_key]["is_active"] = approved
    FAKE_USERS[email_key]["is_admin"] = admin
    if allowed_games is not None:
        FAKE_USERS[email_key]["allowed_games"] = allowed_games
    return True

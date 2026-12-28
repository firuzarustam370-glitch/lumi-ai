import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl, urlencode


class AuthError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def sign_init_data(fields: dict[str, str], bot_token: str) -> str:
    lines = [f"{key}={value}" for key, value in sorted(fields.items()) if key != "hash"]
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    digest = hmac.new(secret, "\n".join(lines).encode(), hashlib.sha256).hexdigest()
    payload = dict(fields)
    payload["hash"] = digest
    return urlencode(payload)


def validate_init_data(init_data: str, bot_token: str, max_age_seconds: int) -> dict:
    if not init_data or not bot_token:
        raise AuthError("Данные входа Telegram отсутствуют")
    pairs = parse_qsl(init_data, keep_blank_values=True)
    received = dict(pairs).get("hash", "")
    lines = [f"{key}={value}" for key, value in pairs if key != "hash"]
    lines.sort()
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, "\n".join(lines).encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received):
        raise AuthError("Подпись Telegram не прошла проверку")
    try:
        auth_date = int(dict(pairs).get("auth_date", "0"))
    except ValueError as exc:
        raise AuthError("Дата входа некорректна") from exc
    if auth_date <= 0 or time.time() - auth_date > max_age_seconds:
        raise AuthError("Срок входа истёк. Откройте академию заново")
    try:
        user = json.loads(dict(pairs).get("user", ""))
    except json.JSONDecodeError as exc:
        raise AuthError("Профиль Telegram не удалось прочитать") from exc
    if "id" not in user:
        raise AuthError("Идентификатор Telegram отсутствует")
    return user

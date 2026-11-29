"""UI language selection.

All user-facing strings go through gettext (`_()`); translations live in
`locales/<lang>/LC_MESSAGES/messages.po`. English is the source language, so the `en`
catalog is empty and msgids are shown as-is. See README "Adding a language".
"""

from typing import Any

from aiogram.types import TelegramObject, User
from aiogram.utils.i18n import I18n, I18nMiddleware, get_i18n

from tvirto.paths import LOCALES_DIR


class LocaleMiddleware(I18nMiddleware):
    """Use the user's Telegram language if it is enabled, else the default."""

    def __init__(self, i18n: I18n, enabled: list[str]) -> None:
        super().__init__(i18n)
        self.enabled = enabled

    async def get_locale(self, event: TelegramObject, data: dict[str, Any]) -> str:
        user: User | None = data.get("event_from_user")
        code = (user.language_code or "")[:2] if user else ""
        return code if code in self.enabled else self.enabled[0]


def setup_i18n(enabled: list[str]) -> LocaleMiddleware:
    i18n = I18n(path=LOCALES_DIR, default_locale=enabled[0], domain="messages")
    return LocaleMiddleware(i18n, enabled)


def current_lang() -> str:
    return get_i18n().current_locale

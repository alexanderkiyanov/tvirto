"""Inline/reply keyboards and callback data for the request wizard."""

from datetime import date

from aiogram.filters.callback_data import CallbackData
from aiogram.types import (
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)
from aiogram.utils.i18n import gettext as _
from aiogram.utils.i18n import lazy_gettext as __
from aiogram.utils.keyboard import InlineKeyboardBuilder

from tvirto import catalog, dates

CATEGORY_LABELS = {
    "furniture": __("🛋 Furniture"),
    "appliances": __("🧊 Appliances"),
    "moving": __("📦 Moving"),
    "building": __("🧱 Building materials"),
    "other": __("❓ Other / not listed"),
}
SIZE_LABELS = {
    "trunk": __("Fits in a car trunk"),
    "minivan": __("Minivan"),
    "van": __("Van (up to ~9 m³)"),
    "truck": __("Truck"),
}
WEIGHT_LABELS = {
    "lt50": __("Up to 50 kg"),
    "lt200": __("50–200 kg"),
    "lt1000": __("200–1000 kg"),
    "gt1000": __("Over 1 t"),
}


class Cat(CallbackData, prefix="cat"):
    code: str


class ItemCb(CallbackData, prefix="item"):
    id: str


class SizeCb(CallbackData, prefix="size"):
    value: str


class WeightCb(CallbackData, prefix="wt"):
    value: str


class QtyCb(CallbackData, prefix="qty"):
    action: str  # inc | dec | ok


class MoreCb(CallbackData, prefix="more"):
    action: str  # add | done


class DayCb(CallbackData, prefix="day"):
    value: str  # today | tomorrow | week | pick | YYYY-MM-DD


class ModeCb(CallbackData, prefix="mode"):
    value: str  # backload | dedicated


class ExtraCb(CallbackData, prefix="ex"):
    key: str  # loaders | no_elevator | done


class ConfirmCb(CallbackData, prefix="cf"):
    action: str  # publish | restart


def main_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=_("📦 Send cargo"), callback_data="new_request")
    return b.as_markup()


def categories() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for code in catalog.CATEGORIES:
        b.button(text=str(CATEGORY_LABELS[code]), callback_data=Cat(code=code))
    b.adjust(2)
    return b.as_markup()


def items(category: str, lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for item in catalog.items_in(category):
        b.button(text=item.name(lang), callback_data=ItemCb(id=item.id))
    b.button(text=_("Not in the list"), callback_data=Cat(code="other"))
    b.adjust(2)
    return b.as_markup()


def sizes() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for code in catalog.SIZE_CLASSES:
        b.button(text=str(SIZE_LABELS[code]), callback_data=SizeCb(value=code))
    b.adjust(2)
    return b.as_markup()


def weights() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for code in catalog.WEIGHT_CLASSES:
        b.button(text=str(WEIGHT_LABELS[code]), callback_data=WeightCb(value=code))
    b.adjust(2)
    return b.as_markup()


def qty(n: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="−", callback_data=QtyCb(action="dec"))
    b.button(text=str(n), callback_data=QtyCb(action="noop"))
    b.button(text="+", callback_data=QtyCb(action="inc"))
    b.button(text=_("✅ Done"), callback_data=QtyCb(action="ok"))
    b.adjust(3, 1)
    return b.as_markup()


def more_items() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=_("➕ Add another item"), callback_data=MoreCb(action="add"))
    b.button(text=_("➡️ Next: route"), callback_data=MoreCb(action="done"))
    b.adjust(1)
    return b.as_markup()


def open_map(webapp_url: str) -> ReplyKeyboardMarkup:
    # sendData() only works for Mini Apps opened from a reply keyboard button.
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=_("🗺 Choose on map"), web_app=WebAppInfo(url=webapp_url))]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def share_phone() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=_("📱 Share my phone number"), request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def day_choice() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=_("Today"), callback_data=DayCb(value="today"))
    b.button(text=_("Tomorrow"), callback_data=DayCb(value="tomorrow"))
    b.button(text=_("Within a week"), callback_data=DayCb(value="week"))
    b.button(text=_("📅 Pick a date"), callback_data=DayCb(value="pick"))
    b.adjust(2)
    return b.as_markup()


def day_grid(today: date) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for d in dates.pick_days(today):
        b.button(text=d.strftime("%d.%m"), callback_data=DayCb(value=d.isoformat()))
    b.adjust(7)
    return b.as_markup()


def mode_choice() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=_("🚚 Backload is fine (cheaper)"), callback_data=ModeCb(value="backload"))
    b.button(text=_("🚛 Dedicated vehicle"), callback_data=ModeCb(value="dedicated"))
    b.adjust(1)
    return b.as_markup()


def extras(loaders: bool, no_elevator: bool) -> InlineKeyboardMarkup:
    def mark(on: bool) -> str:
        return "☑️" if on else "⬜️"

    b = InlineKeyboardBuilder()
    b.button(
        text=f"{mark(loaders)} " + _("Need help with loading"),
        callback_data=ExtraCb(key="loaders"),
    )
    b.button(
        text=f"{mark(no_elevator)} " + _("Upper floor, no elevator"),
        callback_data=ExtraCb(key="no_elevator"),
    )
    b.button(text=_("➡️ Next"), callback_data=ExtraCb(key="done"))
    b.adjust(1)
    return b.as_markup()


def confirm() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=_("✅ Publish"), callback_data=ConfirmCb(action="publish"))
    b.button(text=_("✏️ Start over"), callback_data=ConfirmCb(action="restart"))
    b.adjust(2)
    return b.as_markup()

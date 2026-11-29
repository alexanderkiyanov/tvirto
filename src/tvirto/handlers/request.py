"""Client request wizard: items -> route (map Mini App) -> date -> mode -> extras -> publish.

Deterministic by design: every step is a button or a validated Mini App payload. No LLM.
"""

import logging
from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from aiogram.utils.i18n import gettext as _
from asyncpg import Pool
from pydantic import ValidationError

from tvirto import catalog, dates, db, keyboards, routing
from tvirto.config import Settings
from tvirto.i18n import current_lang
from tvirto.route_payload import RoutePayload, parse_route

log = logging.getLogger(__name__)
router = Router(name="request")

MAX_QTY = 99
MAX_ITEMS = 10


class Wizard(StatesGroup):
    category = State()
    item = State()
    size = State()
    weight = State()
    qty = State()
    more = State()
    route = State()
    day = State()
    mode = State()
    extras = State()
    phone = State()
    confirm = State()


# --- items -------------------------------------------------------------------------------


@router.callback_query(F.data == "new_request")
async def new_request(cb: CallbackQuery, state: FSMContext, pool: Pool, settings: Settings) -> None:
    await cb.answer()
    if await db.active_request_count(pool, cb.from_user.id) >= settings.max_active_requests:
        await cb.message.answer(
            _("You already have {n} active requests. Close one to create a new one.").format(
                n=settings.max_active_requests
            )
        )
        return
    await state.clear()
    await state.update_data(items=[])
    await ask_category(cb.message, state)


async def ask_category(message: Message, state: FSMContext) -> None:
    await state.set_state(Wizard.category)
    await message.answer(_("What do you need to move?"), reply_markup=keyboards.categories())


@router.callback_query(Wizard.category, keyboards.Cat.filter())
@router.callback_query(Wizard.item, keyboards.Cat.filter(F.code == "other"))
async def on_category(cb: CallbackQuery, callback_data: keyboards.Cat, state: FSMContext) -> None:
    await cb.answer()
    if callback_data.code == "other":
        await state.set_state(Wizard.size)
        await cb.message.edit_text(_("How big is it?"), reply_markup=keyboards.sizes())
        return
    await state.set_state(Wizard.item)
    await cb.message.edit_text(
        _("Choose the item:"), reply_markup=keyboards.items(callback_data.code, current_lang())
    )


@router.callback_query(Wizard.item, keyboards.ItemCb.filter())
async def on_item(cb: CallbackQuery, callback_data: keyboards.ItemCb, state: FSMContext) -> None:
    await cb.answer()
    if callback_data.id not in catalog.load_items():
        return
    await state.update_data(current={"item": callback_data.id, "qty": 1})
    await ask_qty(cb, state, 1)


@router.callback_query(Wizard.size, keyboards.SizeCb.filter())
async def on_size(cb: CallbackQuery, callback_data: keyboards.SizeCb, state: FSMContext) -> None:
    await cb.answer()
    if callback_data.value not in catalog.SIZE_CLASSES:
        return
    await state.update_data(current={"size": callback_data.value})
    await state.set_state(Wizard.weight)
    await cb.message.edit_text(_("Roughly how heavy?"), reply_markup=keyboards.weights())


@router.callback_query(Wizard.weight, keyboards.WeightCb.filter())
async def on_weight(
    cb: CallbackQuery, callback_data: keyboards.WeightCb, state: FSMContext
) -> None:
    await cb.answer()
    if callback_data.value not in catalog.WEIGHT_CLASSES:
        return
    data = await state.get_data()
    current = data["current"] | {"weight": callback_data.value, "qty": 1}
    await state.update_data(current=current)
    await ask_qty(cb, state, 1)


async def ask_qty(cb: CallbackQuery, state: FSMContext, n: int) -> None:
    await state.set_state(Wizard.qty)
    await cb.message.edit_text(_("How many?"), reply_markup=keyboards.qty(n))


@router.callback_query(Wizard.qty, keyboards.QtyCb.filter())
async def on_qty(
    cb: CallbackQuery, callback_data: keyboards.QtyCb, state: FSMContext, settings: Settings
) -> None:
    await cb.answer()
    data = await state.get_data()
    current = data["current"]
    n = current["qty"]
    if callback_data.action in ("inc", "dec"):
        n = min(MAX_QTY, n + 1) if callback_data.action == "inc" else max(1, n - 1)
        if n != current["qty"]:
            await state.update_data(current=current | {"qty": n})
            await cb.message.edit_reply_markup(reply_markup=keyboards.qty(n))
        return
    if callback_data.action != "ok":
        return
    items = data["items"] + [current]
    await state.update_data(items=items, current=None)
    await state.set_state(Wizard.more)
    await cb.message.edit_text(
        _("Added. Items so far: {n}.").format(n=len(items)),
        reply_markup=keyboards.more_items() if len(items) < MAX_ITEMS else None,
    )
    if len(items) >= MAX_ITEMS:
        await ask_route(cb.message, state, settings)


@router.callback_query(Wizard.more, keyboards.MoreCb.filter())
async def on_more(
    cb: CallbackQuery, callback_data: keyboards.MoreCb, state: FSMContext, settings: Settings
) -> None:
    await cb.answer()
    if callback_data.action == "add":
        await ask_category(cb.message, state)
    else:
        await ask_route(cb.message, state, settings)


# --- route -------------------------------------------------------------------------------


async def ask_route(message: Message, state: FSMContext, settings: Settings) -> None:
    await state.set_state(Wizard.route)
    await message.answer(
        _(
            "Mark pickup, drop-off and optional stops on the map. "
            "An area is enough — the exact address is shared only after you accept a carrier."
        ),
        reply_markup=keyboards.open_map(settings.webapp_url),
    )


@router.message(Wizard.route, F.web_app_data)
async def on_route(message: Message, state: FSMContext, settings: Settings) -> None:
    try:
        route = parse_route(message.web_app_data.data)
    except (ValidationError, ValueError) as e:
        log.info("bad route payload from %s: %s", message.from_user.id, e)
        await message.answer(_("Could not read the route. Please try again."))
        return
    info = await routing.route_info(settings.osrm_url, route)
    await state.update_data(
        route=route.model_dump(),
        route_km=info.km if info else None,
        route_min=info.minutes if info else None,
    )
    text = _("Route saved.")
    if info:
        text += " " + _("About {km} km, {h} h {m} min by road.").format(
            km=info.km, h=info.minutes // 60, m=info.minutes % 60
        )
    await message.answer(text, reply_markup=ReplyKeyboardRemove())
    await state.set_state(Wizard.day)
    await message.answer(_("When?"), reply_markup=keyboards.day_choice())


@router.message(Wizard.route)
async def on_route_other(message: Message, settings: Settings) -> None:
    await message.answer(
        _("Please use the “Choose on map” button below."),
        reply_markup=keyboards.open_map(settings.webapp_url),
    )


# --- date, mode, extras ------------------------------------------------------------------


@router.callback_query(Wizard.day, keyboards.DayCb.filter())
async def on_day(cb: CallbackQuery, callback_data: keyboards.DayCb, state: FSMContext) -> None:
    await cb.answer()
    today = date.today()
    if callback_data.value == "pick":
        await cb.message.edit_text(_("Pick a date:"), reply_markup=keyboards.day_grid(today))
        return
    try:
        d_from, d_to = dates.window(callback_data.value, today)
    except ValueError:
        return
    await state.update_data(date_from=d_from.isoformat(), date_to=d_to.isoformat())
    await state.set_state(Wizard.mode)
    await cb.message.edit_text(_("What kind of transport?"), reply_markup=keyboards.mode_choice())


@router.callback_query(Wizard.mode, keyboards.ModeCb.filter())
async def on_mode(cb: CallbackQuery, callback_data: keyboards.ModeCb, state: FSMContext) -> None:
    await cb.answer()
    if callback_data.value not in ("backload", "dedicated"):
        return
    await state.update_data(mode=callback_data.value, loaders=False, no_elevator=False)
    await state.set_state(Wizard.extras)
    await cb.message.edit_text(_("Anything else?"), reply_markup=keyboards.extras(False, False))


@router.callback_query(Wizard.extras, keyboards.ExtraCb.filter())
async def on_extras(
    cb: CallbackQuery, callback_data: keyboards.ExtraCb, state: FSMContext, pool: Pool
) -> None:
    await cb.answer()
    data = await state.get_data()
    if callback_data.key in ("loaders", "no_elevator"):
        data[callback_data.key] = not data[callback_data.key]
        await state.update_data(**{callback_data.key: data[callback_data.key]})
        await cb.message.edit_reply_markup(
            reply_markup=keyboards.extras(data["loaders"], data["no_elevator"])
        )
        return
    if await db.get_phone(pool, cb.from_user.id) is None:
        await state.set_state(Wizard.phone)
        await cb.message.answer(
            _(
                "Carriers need a way to reach you. "
                "Your number is shown only to the carrier you accept."
            ),
            reply_markup=keyboards.share_phone(),
        )
        return
    await show_summary(cb.message, state)


@router.message(Wizard.phone, F.contact)
async def on_phone(message: Message, state: FSMContext, pool: Pool) -> None:
    contact = message.contact
    if contact.user_id != message.from_user.id:
        await message.answer(_("Please share your own number with the button."))
        return
    await db.set_phone(pool, message.from_user.id, contact.phone_number)
    await message.answer(_("Thanks!"), reply_markup=ReplyKeyboardRemove())
    await show_summary(message, state)


# --- summary & publish -------------------------------------------------------------------


def _item_line(i: dict, lang: str) -> str:
    if i.get("item"):
        name = catalog.load_items()[i["item"]].name(lang)
    else:
        name = f"{keyboards.SIZE_LABELS[i['size']]}, {keyboards.WEIGHT_LABELS[i['weight']]}"
    return f"• {name} × {i['qty']}"


async def show_summary(message: Message, state: FSMContext) -> None:
    lang = current_lang()
    data = await state.get_data()
    route = RoutePayload.model_validate(data["route"])
    lines = [_("<b>Your request</b>"), *(_item_line(i, lang) for i in data["items"])]
    lines.append(
        _("Pickup area: ±{a} km · Drop-off area: ±{b} km · Stops: {n}").format(
            a=route.origin.radius_m / 1000,
            b=route.destination.radius_m / 1000,
            n=len(route.points) - 2,
        )
    )
    if data.get("route_km"):
        lines.append(_("Distance: ~{km} km").format(km=data["route_km"]))
    lines.append(_("Dates: {a} – {b}").format(a=data["date_from"], b=data["date_to"]))
    lines.append(_("Backload is fine") if data["mode"] == "backload" else _("Dedicated vehicle"))
    if data["loaders"]:
        lines.append(_("Needs help with loading"))
    if data["no_elevator"]:
        lines.append(_("Upper floor, no elevator"))
    await state.set_state(Wizard.confirm)
    await message.answer("\n".join(lines), reply_markup=keyboards.confirm())


@router.callback_query(Wizard.confirm, keyboards.ConfirmCb.filter())
async def on_confirm(
    cb: CallbackQuery, callback_data: keyboards.ConfirmCb, state: FSMContext, pool: Pool
) -> None:
    await cb.answer()
    if callback_data.action == "restart":
        await state.clear()
        await state.update_data(items=[])
        await ask_category(cb.message, state)
        return
    data = await state.get_data()
    req_id = await db.create_request(
        pool,
        db.NewRequest(
            client_id=cb.from_user.id,
            mode=data["mode"],
            date_from=date.fromisoformat(data["date_from"]),
            date_to=date.fromisoformat(data["date_to"]),
            loaders=data["loaders"],
            no_elevator=data["no_elevator"],
            items=data["items"],
            route=RoutePayload.model_validate(data["route"]),
            route_km=data.get("route_km"),
            route_min=data.get("route_min"),
        ),
    )
    await state.clear()
    await cb.message.edit_reply_markup(reply_markup=None)
    # TODO(next slice): match trips/carriers and notify them.
    await cb.message.answer(
        _("Published (#{id}). We will send you carriers' offers here.").format(id=req_id)
    )

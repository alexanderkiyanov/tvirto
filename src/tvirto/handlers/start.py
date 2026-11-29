from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from aiogram.utils.i18n import gettext as _
from aiogram.utils.i18n import lazy_gettext as __
from asyncpg import Pool

from tvirto import db, keyboards
from tvirto.i18n import current_lang

router = Router(name="start")

TRUST_NOTE = __(
    "Tvirto never takes money for transport and never asks for prepayment, card details "
    "or login codes. If someone does so in Tvirto's name, it is a scam."
)


@router.message(CommandStart())
async def start(message: Message, state: FSMContext, pool: Pool) -> None:
    await state.clear()
    user = message.from_user
    if user is None:
        return
    await db.upsert_user(pool, user.id, user.username, user.full_name, current_lang())
    await message.answer(
        _(
            "Hi! Tvirto finds a driver who is already going your way.\n\n"
            "Describe what to move and where — carriers will send you their prices.\n\n"
            "🔒 {trust}"
        ).format(trust=str(TRUST_NOTE)),
        reply_markup=keyboards.main_menu(),
    )

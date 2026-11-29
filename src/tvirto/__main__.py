import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage

from tvirto import db, handlers
from tvirto.config import get_settings
from tvirto.i18n import setup_i18n

DRAFT_TTL_S = 24 * 3600


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = get_settings()

    pool = await db.create_pool(settings.database_url)
    await db.migrate(pool)

    # Temporary RU host: api.telegram.org is reachable only through a SOCKS5 tunnel.
    session = AiohttpSession(proxy=settings.tg_proxy) if settings.tg_proxy else None
    bot = Bot(
        settings.bot_token,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    # Unfinished drafts expire 24 h after the last action.
    storage = RedisStorage.from_url(
        settings.redis_url, state_ttl=DRAFT_TTL_S, data_ttl=DRAFT_TTL_S
    )
    dp = Dispatcher(storage=storage)
    dp["pool"] = pool
    dp["settings"] = settings
    setup_i18n(settings.locales).setup(dp)
    dp.include_router(handlers.router())

    try:
        await dp.start_polling(bot)
    finally:
        await pool.close()


if __name__ == "__main__":
    asyncio.run(main())

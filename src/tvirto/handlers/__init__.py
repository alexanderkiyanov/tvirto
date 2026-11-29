from aiogram import Router

from tvirto.handlers import request, start


def router() -> Router:
    r = Router()
    r.include_router(start.router)
    r.include_router(request.router)
    return r

def test_bot_modules_import():
    # Catches missing runtime deps (e.g. Babel for lazy gettext) at import time.
    import tvirto.__main__  # noqa: F401
    import tvirto.handlers  # noqa: F401

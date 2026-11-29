from datetime import date

import pytest

from tvirto import dates

TODAY = date(2026, 12, 1)


def test_windows():
    assert dates.window("today", TODAY) == (TODAY, TODAY)
    assert dates.window("tomorrow", TODAY) == (date(2026, 12, 2), date(2026, 12, 2))
    assert dates.window("week", TODAY) == (TODAY, date(2026, 12, 7))
    assert dates.window("2026-12-10", TODAY) == (date(2026, 12, 10), date(2026, 12, 10))


@pytest.mark.parametrize("bad", ["2026-11-30", "2027-01-01", "garbage"])
def test_rejects_out_of_range(bad):
    with pytest.raises(ValueError):
        dates.window(bad, TODAY)

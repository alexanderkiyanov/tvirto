from tvirto import catalog


def test_catalog_loads_and_is_consistent():
    items = catalog.load_items()
    assert len(items) >= 20
    for item in items.values():
        assert item.category in catalog.CATEGORIES
        assert item.name("en")
        assert len(f"item:{item.id}".encode()) <= 64  # Telegram callback_data limit


def test_missing_translation_falls_back_to_english():
    item = next(iter(catalog.load_items().values()))
    assert item.name("ka") == item.name("en")


def test_every_listed_category_has_items_or_is_other():
    for cat in catalog.CATEGORIES:
        assert catalog.items_in(cat) or cat == "other"

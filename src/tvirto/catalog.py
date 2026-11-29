"""Catalog of typical items and generic size/weight classes.

Item names live in `data/items.csv` as `name_<lang>` columns. Adding a language means adding
a column; missing names fall back to English.
"""

import csv
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from tvirto.paths import DATA_DIR

CATEGORIES = ("furniture", "appliances", "moving", "building", "other")

# Used when the item is not in the catalog: what vehicle it fits in, and rough weight.
SIZE_CLASSES = ("trunk", "minivan", "van", "truck")
WEIGHT_CLASSES = ("lt50", "lt200", "lt1000", "gt1000")


@dataclass(frozen=True)
class Item:
    id: str
    category: str
    length_cm: int
    width_cm: int
    height_cm: int
    weight_kg: int
    names: dict[str, str] = field(hash=False, compare=False)

    def name(self, lang: str) -> str:
        return self.names.get(lang) or self.names["en"]


@lru_cache
def load_items(path: Path = DATA_DIR / "items.csv") -> dict[str, Item]:
    items: dict[str, Item] = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            names = {k[5:]: v for k, v in row.items() if k.startswith("name_") and v}
            item = Item(
                id=row["id"],
                category=row["category"],
                length_cm=int(row["length_cm"]),
                width_cm=int(row["width_cm"]),
                height_cm=int(row["height_cm"]),
                weight_kg=int(row["weight_kg"]),
                names=names,
            )
            if item.id in items:
                raise ValueError(f"duplicate item id {item.id!r}")
            if item.category not in CATEGORIES:
                raise ValueError(f"unknown category {item.category!r} for {item.id!r}")
            items[item.id] = item
    return items


def items_in(category: str) -> list[Item]:
    return [i for i in load_items().values() if i.category == category]

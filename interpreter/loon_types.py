import os
from typing import Tuple, Union

class LoonEnum:
    """Represents the entire enumerated type collection."""
    def __init__(self, type_name: str):
        self.type_name = type_name
        self.items: dict[str, LoonEnumItem] = {}

    def add_item(self, item_name: str, value: int):
        self.items[item_name] = LoonEnumItem(self.type_name, item_name, value)


class LoonEnumItem:
    """Represents a single literal value of an enumerated type."""
    def __init__(self, type_name: str, item_name: str, value: int):
        self.type_name = type_name
        self.item_name = item_name
        self.value = value

    def __repr__(self):
        return self.item_name

    def __eq__(self, other):
        return self.type_name == other.type_name and self.item_name == other.item_name


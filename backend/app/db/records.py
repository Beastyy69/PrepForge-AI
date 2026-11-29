# ===== Yeh file kya karti hai =====
# Database row (dict) ko simple Python object banata hai: row["email"] -> user.email.
# Saath me "kya badla" track karta hai, taaki UPDATE me sirf badle hue columns jaayein.

"""Plain Python records for database rows."""

import copy


class Record:
    """A database row as an object.

    Record({"id": 1, "email": "a@b.c"}).email == "a@b.c"

    `remember()` stores a copy of the current column values; `changes()` later tells
    which columns were modified in Python, so we can UPDATE only those columns.
    """

    def __init__(self, row: dict | None = None, **extra) -> None:
        self.__dict__.update(row or {})
        self.__dict__.update(extra)

    def remember(self, *columns: str) -> "Record":
        self.__dict__["_saved"] = {c: copy.deepcopy(getattr(self, c)) for c in columns}
        return self

    def changes(self) -> dict:
        saved = self.__dict__.get("_saved", {})
        return {c: getattr(self, c) for c, old in saved.items() if getattr(self, c) != old}

    def __repr__(self) -> str:
        cols = {k: v for k, v in self.__dict__.items() if not k.startswith("_")}
        return f"{type(self).__name__}({cols})"


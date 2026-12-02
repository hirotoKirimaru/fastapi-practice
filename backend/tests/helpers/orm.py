"""テストで SQLAlchemy のクエリを組み立てるときの型の橋渡し"""

from typing import Any

from sqlalchemy.orm import QueryableAttribute


def rel(attribute: object) -> QueryableAttribute[Any]:
    """SQLModel の Relationship（`User.organization` など）をローダーオプションに渡せる型にする。

    SQLModel はリレーションをモデルの型（`Organization | None` / `list[Post]`）で宣言するので、
    クラス属性として参照しても型チェッカーには QueryableAttribute に見えない（実行時は
    InstrumentedAttribute）。`col()` はカラム用で、戻り値の Mapped は joinedload の引数に合わない。
    """
    assert isinstance(attribute, QueryableAttribute), attribute
    return attribute

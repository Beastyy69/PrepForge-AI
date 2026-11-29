# ===== Yeh file kya karti hai =====
# Common schemas jo kai jagah use hote hain.

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


# Database object ko seedha JSON response me badalne deta hai.
class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# Pagination wala response: items + total + page number.
class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class Message(BaseModel):
    message: str

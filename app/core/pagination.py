from math import ceil
from typing import Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel

T = TypeVar("T")

class PaginationParams:
    def __init__(self, page: int = Query(1, ge=1), size: int = Query(10, gen=1, le=100)) -> None:
        self.page = page
        self.size = size
        
    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size
    
class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    size: int
    pages: int
    
    @classmethod
    def create(cls, items: list[T], total: int, params: PaginationParams) -> "Page[T]":
        return cls(items=items, total=total, page=params.page, size=params.size, pages=ceil(total / params.size))
    
    
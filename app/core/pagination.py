"""Paged, sorted lists (SRS-LST-01): page, page_size, sort -> {items, page, page_size, total}."""

from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, Query
from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.core.errors import AppError

MAX_PAGE_SIZE = 100


@dataclass(frozen=True)
class PageParams:
    page: int = 1
    page_size: int = 20
    sort: str | None = None


def page_params(
    page: Annotated[int, Query(ge=1, description="Page number, from 1")] = 1,
    page_size: Annotated[
        int, Query(ge=1, le=MAX_PAGE_SIZE, description="Items per page, 1 to 100")
    ] = 20,
    sort: Annotated[
        str | None, Query(description="Field to sort by; prefix with - for descending")
    ] = None,
) -> PageParams:
    """FastAPI dependency reading the list parameters."""
    return PageParams(page=page, page_size=page_size, sort=sort)


PageDep = Annotated[PageParams, Depends(page_params)]


class Page[T](BaseModel):
    items: list[T]
    page: int
    page_size: int
    total: int


def _order_by(sort: str, allowed: dict[str, ColumnElement[Any]]) -> ColumnElement[Any]:
    descending = sort.startswith("-")
    name = sort[1:] if descending else sort
    if name not in allowed:
        raise AppError(
            "VALIDATION_ERROR", 422,
            details={"fields": [{
                "field": "sort", "location": "query",
                "reason": "Sort by one of: " + ", ".join(sorted(allowed)),
            }]},
        )
    column = allowed[name]
    return column.desc() if descending else column.asc()


def paginate(
    session: Session,
    query: Select[Any],
    params: PageParams,
    allowed: dict[str, ColumnElement[Any]],
    default_sort: str,
    id_column: ColumnElement[Any],
) -> tuple[list[Any], int]:
    """Run the query for one page; return (rows, total). id_column keeps the order stable."""
    order = _order_by(params.sort or default_sort, allowed)
    total = session.scalar(select(func.count()).select_from(query.order_by(None).subquery())) or 0
    rows = session.scalars(
        query.order_by(order, id_column.asc())
        .offset((params.page - 1) * params.page_size)
        .limit(params.page_size)
    ).all()
    return list(rows), total


def page_of(items: list[Any], params: PageParams, total: int) -> dict[str, Any]:
    """Response body for a list."""
    return {"items": items, "page": params.page, "page_size": params.page_size, "total": total}

"""Shared FastAPI dependencies for React-Admin v5 compatible list endpoints.

ra-data-simple-rest v5 sends:
  range=["[0,24]"]   -> offset=0, limit=25
  sort=["field","ASC"]   -> sort field + direction
  filter={"key":"val"}   -> JSON filter object

Older flat params (_start, _end, _sort, _order) are also supported as fallback.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from fastapi import Query


@dataclass
class ListParams:
    offset: int
    limit: int
    sort_field: str
    sort_dir: str
    filters: dict


def parse_list_params(
    range: str | None = Query(None),
    sort: str | None = Query(None),
    filter: str | None = Query(None),
    _start: int = Query(0),
    _end: int = Query(25),
    _sort: str = Query("created_at"),
    _order: str = Query("DESC"),
) -> ListParams:
    """Normalize RA v5 range/sort/filter params into a simple ListParams object."""
    # Pagination
    if range:
        try:
            r = json.loads(range)
            offset = int(r[0])
            limit = int(r[1]) - int(r[0]) + 1
        except (ValueError, IndexError, json.JSONDecodeError):
            offset, limit = _start, _end - _start
    else:
        offset, limit = _start, _end - _start

    # Sorting
    if sort:
        try:
            s = json.loads(sort)
            sort_field = s[0]
            sort_dir = s[1].upper()
        except (ValueError, IndexError, json.JSONDecodeError):
            sort_field, sort_dir = _sort, _order.upper()
    else:
        sort_field, sort_dir = _sort, _order.upper()

    # Filters
    filters: dict = {}
    if filter:
        try:
            filters = json.loads(filter)
        except json.JSONDecodeError:
            pass

    return ListParams(offset=offset, limit=limit, sort_field=sort_field, sort_dir=sort_dir, filters=filters)

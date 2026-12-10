"""Load named SQL statements from .sql files.

A statement starts with a name and a result mode:

    -- :name list_tasks :many

Supported modes: one, many, scalar, affected. The rest of the block is the SQL
sent to the database with bound parameters.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

_NAME = re.compile(r"^--\s*:name\s+(\w+)\s+:(one|many|scalar|affected)\s*$", re.MULTILINE)


@dataclass(frozen=True)
class Query:
    name: str
    mode: str
    sql: str

    async def execute(self, session: AsyncSession, **params: object) -> Any:
        result = await session.execute(text(self.sql), params)
        if self.mode == "one":
            row = result.mappings().one_or_none()
            return dict(row) if row is not None else None
        if self.mode == "many":
            return [dict(row) for row in result.mappings().all()]
        if self.mode == "scalar":
            return result.scalar_one()
        if self.mode == "affected":
            return getattr(result, "rowcount", 0)
        raise ValueError(f"Unknown query mode: {self.mode}")


def parse_queries(source: str) -> dict[str, Query]:
    matches = list(_NAME.finditer(source))
    queries: dict[str, Query] = {}
    for index, match in enumerate(matches):
        name, mode = match.group(1), match.group(2)
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(source)
        sql = source[start:end].strip()
        if not sql:
            raise ValueError(f"Query {name!r} has no SQL")
        queries[name] = Query(name=name, mode=mode, sql=sql)
    return queries


def load_queries(directory: Path) -> dict[str, Query]:
    queries: dict[str, Query] = {}
    for path in sorted(directory.glob("*.sql")):
        for name, query in parse_queries(path.read_text()).items():
            if name in queries:
                raise ValueError(f"Duplicate query name: {name}")
            queries[name] = query
    return queries

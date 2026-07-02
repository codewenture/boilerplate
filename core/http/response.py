"""Response utilities — camelCase serialization and standard API envelope."""

import json
from datetime import date, datetime, timezone
from typing import Any

from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


def _serialize(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {to_camel(k): _serialize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_serialize(i) for i in obj]
    if isinstance(obj, datetime):
        if obj.tzinfo is None:
            obj = obj.replace(tzinfo=timezone.utc)
        return obj.isoformat().replace("+00:00", "Z")
    if isinstance(obj, date):
        return obj.isoformat()
    return obj


class CamelJSONResponse(JSONResponse):
    """JSONResponse that converts all response keys to camelCase automatically."""

    def render(self, content: Any) -> bytes:
        return json.dumps(
            _serialize(content),
            ensure_ascii=False,
            allow_nan=False,
            indent=None,
            separators=(",", ":"),
        ).encode("utf-8")


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any = None
    model_config = ConfigDict(populate_by_name=True)


class PaginatedMeta(BaseModel):
    limit: int
    total: int | None = None
    offset: int | None = None
    next_cursor: str | None = None
    has_next: bool | None = None
    model_config = ConfigDict(populate_by_name=True)


class ApiResponse:
    """Factory for standard response envelopes. Used at the router level."""

    @staticmethod
    def success(data: Any) -> dict:
        return {"success": True, "data": data}

    @staticmethod
    def paginated(page: dict) -> dict:
        meta = PaginatedMeta(**{k: page.get(k) for k in PaginatedMeta.model_fields})
        return {
            "success": True,
            "data": page["records"],
            "meta": meta.model_dump(exclude_none=True),
        }

    @staticmethod
    def error(code: str, message: str, status_code: int = 400, details: Any = None) -> CamelJSONResponse:
        error = ErrorDetail(code=code, message=message, details=details)
        return CamelJSONResponse(
            status_code=status_code,
            content={"success": False, "error": error.model_dump(exclude_none=True)},
        )

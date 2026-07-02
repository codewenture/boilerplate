"""Base Pydantic schema with camelCase alias support and XSS protection."""

from pydantic import BaseModel, ConfigDict, model_validator
from pydantic.alias_generators import to_camel


def _sanitize(value: object) -> object:
    """Recursively escape HTML chars in any string, nested dict, or list."""
    if isinstance(value, str):
        return value.replace("<", "&lt;").replace(">", "&gt;")
    if isinstance(value, dict):
        return {k: _sanitize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize(item) for item in value]
    return value


class BaseSchema(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    @model_validator(mode="before")
    @classmethod
    def _strip_html(cls, values: dict) -> dict:
        if not isinstance(values, dict):
            return values
        return {k: _sanitize(v) for k, v in values.items()}

"""Pagination utility for in-memory collections."""


def paginate(items: list, offset: int, limit: int) -> dict:
    """Slice a list into a paginated response envelope."""
    return {
        "total": len(items),
        "offset": offset,
        "limit": limit,
        "records": items[offset: offset + limit],
    }

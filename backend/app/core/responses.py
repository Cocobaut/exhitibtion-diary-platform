from typing import Any, Optional


def ok(data: Any = None, message: Optional[str] = None, key: str = "data") -> dict:
    """Format standard API success response."""
    res = {"success": True}
    if message is not None:
        res["message"] = message
    if data is not None:
        res[key] = data
    return res

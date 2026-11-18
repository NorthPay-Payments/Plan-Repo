"""Placeholder API-key auth dependency (synthetic keys only)."""
from fastapi import Header, HTTPException

API_KEYS = {"test_key_synthetic_123"}


def require_api_key(x_api_key: str = Header(...)) -> str:
    if x_api_key not in API_KEYS:
        raise HTTPException(status_code=401, detail="invalid api key")
    return x_api_key

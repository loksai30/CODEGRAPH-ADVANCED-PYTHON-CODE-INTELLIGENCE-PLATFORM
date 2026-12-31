def verify_token(token: str) -> bool:
    """Validate a demonstration token."""
    return bool(token and token.startswith("demo-"))

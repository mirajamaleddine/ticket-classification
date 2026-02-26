"""Rate limiting placeholder for V1. TODO: implement actual rate limiting."""
from fastapi import Request


async def rate_limit_placeholder(request: Request) -> None:
    """Placeholder: no-op. Replace with real rate limiter (e.g. slowapi, Redis)."""
    # TODO: check request.client.host or API key, increment counter, reject if over limit
    pass

from fastapi import HTTPException

from app.core.rate_limit import SlidingWindowLimiter


def test_sliding_window_limits_and_resets():
    limiter = SlidingWindowLimiter()
    limiter.check("citizen-a", 2, now=1)
    limiter.check("citizen-a", 2, now=2)
    try:
        limiter.check("citizen-a", 2, now=3)
    except HTTPException as exc:
        assert exc.status_code == 429
    else:
        raise AssertionError("Expected rate limit")
    limiter.check("citizen-b", 2, now=3)
    limiter.check("citizen-a", 2, now=62)

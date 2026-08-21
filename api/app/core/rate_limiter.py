from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings

# Redis backed so the counter survives process restarts and would stay
# correct even if this ran as more than one worker process, unlike an
# in memory counter that resets per process.
limiter = Limiter(key_func=get_remote_address, storage_uri=settings.redis_url)
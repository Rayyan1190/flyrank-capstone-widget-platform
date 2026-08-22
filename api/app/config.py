from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Every value here is read once at startup instead of scattered
    # os.environ calls, so a missing env var fails fast in one place.
    database_url: str
    redis_url: str
    jwt_secret: str
    jwt_expire_minutes: int = 60
    geo_provider_a_url: str
    geo_provider_b_url: str
    smtp_host: str
    smtp_port: int
    cors_allowed_origins: str
    rate_limit_per_minute: int = 10
    # Where widget.v1.js itself is served from, this is what the
    # generated embed snippet points at, not to be confused with
    # cors_allowed_origins, which is the customer site's own origin.
    public_api_base_url: str = "http://localhost:8000"

    class Config:
        env_file = ".env"


# Built once and imported everywhere, so every module shares the same
# validated config instead of re parsing the environment each time.
settings = Settings()
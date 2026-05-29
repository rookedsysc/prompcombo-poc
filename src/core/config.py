from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str
    db_pool_size: int = 20
    db_max_overflow: int = 10
    db_pool_recycle: int = 1800


settings = Settings()

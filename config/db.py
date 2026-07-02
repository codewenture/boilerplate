"""Database connection settings.

.env keys
---------
DB_ENABLED          Enable database support          (default: true)
DB_DRIVER           mysql | postgres | sqlite         (default: mysql)

DB_HOST             Database host                     (default: localhost)
DB_PORT             Database port                     (0 = auto per driver)
DB_NAME             Database / schema name
DB_USER             Database user
DB_PASSWORD         Database password

DATABASE_URL        Full async URL — overrides all above when set
DATABASE_SYNC_URL   Full sync URL for Alembic        (overrides when set)

DB_ECHO             Log SQL statements               (default: false)
DB_POOL_SIZE        Persistent connections           (default: 5)
DB_MAX_OVERFLOW     Extra connections                (default: 10)
DB_POOL_TIMEOUT     Seconds to wait for connection   (default: 30)
DB_POOL_RECYCLE     Recycle connections after N secs (default: 1800)

Driver packages required per DB_DRIVER
---------------------------------------
  mysql    → aiomysql>=0.2.0, pymysql>=1.1.3
  postgres → asyncpg>=0.29.0, psycopg2-binary>=2.9.9
  sqlite   → aiosqlite>=0.20.0   (testing / local only)
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

_ASYNC_DRIVERS = {
    "mysql":    "mysql+aiomysql",
    "postgres": "postgresql+asyncpg",
    "sqlite":   "sqlite+aiosqlite",
}

_SYNC_DRIVERS = {
    "mysql":    "mysql+pymysql",
    "postgres": "postgresql+psycopg2",
    "sqlite":   "sqlite",
}

_DEFAULT_PORTS = {
    "mysql":    3306,
    "postgres": 5432,
    "sqlite":   0,
}


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )

    DB_ENABLED: bool = True
    DB_DRIVER: str = "mysql"         # mysql | postgres | sqlite

    DB_HOST: str = "localhost"
    DB_PORT: int = 0                 # 0 = use driver default from _DEFAULT_PORTS
    DB_NAME: str = ""
    DB_USER: str = ""
    DB_PASSWORD: str = ""

    # Full URL override — set this instead of the individual fields above
    DATABASE_URL: str = ""
    DATABASE_SYNC_URL: str = ""

    DB_ECHO: bool = False

    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800      # 30 min — prevents idle-timeout disconnects

    @property
    def _port(self) -> int:
        return self.DB_PORT or _DEFAULT_PORTS.get(self.DB_DRIVER, 3306)

    @property
    def async_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        driver = _ASYNC_DRIVERS.get(self.DB_DRIVER)
        if not driver:
            raise ValueError(
                f"Unsupported DB_DRIVER: {self.DB_DRIVER!r}. "
                "Valid options: mysql, postgres, sqlite."
            )
        if self.DB_DRIVER == "sqlite":
            return f"{driver}:///{self.DB_NAME}"
        return (
            f"{driver}://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self._port}/{self.DB_NAME}"
        )

    @property
    def sync_url(self) -> str:
        """Sync URL used by Alembic migrations."""
        if self.DATABASE_SYNC_URL:
            return self.DATABASE_SYNC_URL
        driver = _SYNC_DRIVERS.get(self.DB_DRIVER)
        if not driver:
            raise ValueError(
                f"Unsupported DB_DRIVER: {self.DB_DRIVER!r}. "
                "Valid options: mysql, postgres, sqlite."
            )
        if self.DB_DRIVER == "sqlite":
            return f"{driver}:///{self.DB_NAME}"
        return (
            f"{driver}://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self._port}/{self.DB_NAME}"
        )


@lru_cache()
def get_db_settings() -> DatabaseSettings:
    return DatabaseSettings()

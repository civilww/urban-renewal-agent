"""Runtime configuration loaded from local environment variables only."""

from __future__ import annotations

from dataclasses import dataclass
from os import environ, getenv
from pathlib import Path


def load_local_dotenv(path: Path = Path(".env")) -> None:
    """Load missing environment values from a local .env file without overriding the system."""

    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.isidentifier() and key not in environ:
            environ[key] = value.strip().strip(chr(34)).strip(chr(39))


@dataclass(frozen=True)
class MysqlSettings:
    host: str
    port: int
    database: str
    user: str
    password: str


@dataclass(frozen=True)
class MilvusSettings:
    uri: str
    database: str
    collection: str
    vector_dim: int | None


@dataclass(frozen=True)
class AppSettings:
    mysql: MysqlSettings
    redis_url: str
    milvus: MilvusSettings

    @classmethod
    def from_environment(cls) -> AppSettings:
        load_local_dotenv()
        raw_dimension = getenv("MILVUS_VECTOR_DIM", "512")
        return cls(
            mysql=MysqlSettings(
                host=getenv("MYSQL_HOST", "127.0.0.1"),
                port=int(getenv("MYSQL_PORT", "3306")),
                database=getenv("MYSQL_DATABASE", "urban_renewal_agent"),
                user=getenv("MYSQL_USER", ""),
                password=getenv("MYSQL_PASSWORD", ""),
            ),
            redis_url=getenv("REDIS_URL", "redis://127.0.0.1:6379/0"),
            milvus=MilvusSettings(
                uri=getenv("MILVUS_URI", "http://127.0.0.1:19530"),
                database=getenv("MILVUS_DATABASE", "urban_renewal_agent"),
                collection=getenv("MILVUS_COLLECTION", "document_chunks_bge_small_zh_v1"),
                vector_dim=int(raw_dimension) if raw_dimension else None,
            ),
        )

    def missing_resource_setup_values(self) -> tuple[str, ...]:
        missing: list[str] = []
        if not self.mysql.user:
            missing.append("MYSQL_USER")
        if not self.mysql.password:
            missing.append("MYSQL_PASSWORD")
        if self.milvus.vector_dim is None:
            missing.append("MILVUS_VECTOR_DIM")
        return tuple(missing)

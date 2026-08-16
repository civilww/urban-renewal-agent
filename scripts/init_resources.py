"""Create isolated MySQL and Milvus resources after local .env is configured.

This script deliberately performs no action unless a concrete command is provided.
It never prints passwords and does not ingest documents.
"""

from __future__ import annotations

import argparse
import re
import sys

from urban_renewal_agent.config import AppSettings

IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")


def ensure_identifier(value: str, label: str) -> str:
    if not IDENTIFIER.fullmatch(value):
        raise ValueError(f"{label} must be an SQL/Milvus identifier, got {value!r}")
    return value


def create_mysql_database(settings: AppSettings) -> None:
    import pymysql

    database = ensure_identifier(settings.mysql.database, "MYSQL_DATABASE")
    connection = pymysql.connect(
        host=settings.mysql.host,
        port=settings.mysql.port,
        user=settings.mysql.user,
        password=settings.mysql.password,
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
            )
    finally:
        connection.close()


def create_milvus_database(settings: AppSettings) -> None:
    from pymilvus import connections, db

    database = ensure_identifier(settings.milvus.database, "MILVUS_DATABASE")
    connections.connect(alias="resource_setup", uri=settings.milvus.uri)
    try:
        if database not in db.list_database(using="resource_setup"):
            db.create_database(database_name=database, using="resource_setup")
    finally:
        connections.disconnect(alias="resource_setup")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Print required values without connecting.")
    parser.add_argument("--create-mysql-database", action="store_true")
    parser.add_argument("--create-milvus-database", action="store_true")
    args = parser.parse_args()

    settings = AppSettings.from_environment()
    missing = settings.missing_resource_setup_values()
    if args.check:
        print("Resource setup values missing:" if missing else "Resource setup values complete.")
        for name in missing:
            print(f"- {name}")
        return 0 if not missing else 1

    if not args.create_mysql_database and not args.create_milvus_database:
        parser.error("choose --check, --create-mysql-database, or --create-milvus-database")
    if missing:
        print("Cannot create resources until these .env values are configured:", file=sys.stderr)
        for name in missing:
            print(f"- {name}", file=sys.stderr)
        return 2
    if args.create_mysql_database:
        create_mysql_database(settings)
        print(f"MySQL database ensured: {settings.mysql.database}")
    if args.create_milvus_database:
        create_milvus_database(settings)
        print(f"Milvus database ensured: {settings.milvus.database}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

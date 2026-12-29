"""Charge les seeds CSV dans dbt_raw avec COPY, puis laisse dbt transformer les données."""

import csv
import os
import time
from pathlib import Path

import psycopg2
from psycopg2 import sql

SEEDS = Path("/projet/entrepot_vols/seeds")
EXPECTED_COUNTS = {
    "airlines": 16,
    "airports": 1458,
    "flights": 336776,
    "planes": 3322,
}


def connect():
    for attempt in range(1, 31):
        try:
            conn = psycopg2.connect(
                host=os.getenv("POSTGRES_HOST", "postgres"),
                port=5432,
                dbname="entrepot",
                user="postgres",
                password=os.environ["POSTGRES_PASSWORD"],
            )
            conn.autocommit = True
            return conn
        except psycopg2.OperationalError:
            if attempt == 30:
                raise
            print(f"PostgreSQL n'est pas encore prêt ({attempt}/30).")
            time.sleep(2)


def load_seed(cursor, path):
    table = path.stem
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        header = next(csv.reader(handle))

    if not header or any(not name.strip() for name in header):
        raise ValueError(f"En-tête CSV invalide dans {path.name}: {header}")
    if len(header) != len(set(header)):
        raise ValueError(f"Colonnes dupliquées dans {path.name}")

    cursor.execute(
        sql.SQL("CREATE TABLE IF NOT EXISTS dbt_raw.{} ({})").format(
            sql.Identifier(table),
            sql.SQL(", ").join(
                sql.SQL("{} TEXT").format(sql.Identifier(column)) for column in header
            ),
        )
    )
    cursor.execute(sql.SQL("TRUNCATE TABLE dbt_raw.{}").format(sql.Identifier(table)))

    copy_query = sql.SQL(
        "COPY dbt_raw.{} ({}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE, NULL '')"
    ).format(
        sql.Identifier(table),
        sql.SQL(", ").join(sql.Identifier(column) for column in header),
    )
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        cursor.copy_expert(copy_query.as_string(cursor), handle)

    cursor.execute(sql.SQL("SELECT COUNT(*) FROM dbt_raw.{}").format(sql.Identifier(table)))
    count = cursor.fetchone()[0]
    expected = EXPECTED_COUNTS[table]
    if count != expected:
        raise RuntimeError(f"{table}: {count} lignes chargées au lieu de {expected}")
    print(f"COPY {table}: {count} lignes contrôlées.", flush=True)


def main():
    started = time.monotonic()
    with connect() as conn:
        with conn.cursor() as cursor:
            cursor.execute("CREATE SCHEMA IF NOT EXISTS dbt_raw")
            for table in EXPECTED_COUNTS:
                load_seed(cursor, SEEDS / f"{table}.csv")
    print(f"Chargement brut terminé en {time.monotonic() - started:.1f} s.", flush=True)


if __name__ == "__main__":
    main()

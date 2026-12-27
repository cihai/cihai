"""Fetch + extract + transform + load UNIHAN dataset to Cihai."""

from __future__ import annotations

import dataclasses
import typing as t

import sqlalchemy
import sqlalchemy.sql.schema
from sqlalchemy import Column, String, Table
from sqlalchemy.engine import Engine

from unihan_etl import core as unihan
from unihan_etl.constants import UNIHAN_MANIFEST
from unihan_etl.util import merge_dict

from .constants import UNIHAN_ETL_DEFAULT_OPTIONS, UNIHAN_FIELDS

if t.TYPE_CHECKING:
    from unihan_etl.options import Options as UnihanOptions


def bootstrap_unihan(
    engine: Engine,
    metadata: sqlalchemy.sql.schema.MetaData,
    options: dict[str, object] | UnihanOptions | None = None,
) -> None:
    """UNIHAN bootstrap script (download from web, import to database).

    An existing table whose columns differ from :data:`UNIHAN_FIELDS` is replaced.
    That downloads UNIHAN again, since the cached copy can predate a new field,
    unless ``options`` sets ``cache``. If the rebuild fails, the old table stays.
    """
    if options is None:
        options = {}

    """Download, extract and import unihan to database."""
    merged_options = merge_dict(
        UNIHAN_ETL_DEFAULT_OPTIONS.copy(),
        options if isinstance(options, dict) else dataclasses.asdict(options),
    )

    outdated = None if is_bootstrapped(metadata) else metadata.tables.get(TABLE_NAME)
    merged_options.setdefault("cache", outdated is None)

    unihan_pkgr = unihan.Packager(merged_options)
    unihan_pkgr.download()
    data = unihan_pkgr.export()

    if outdated is not None:
        table = create_unihan_table(UNIHAN_FIELDS, sqlalchemy.MetaData())
        with engine.begin() as conn:
            if conn.dialect.name == "sqlite":
                # sqlite3 opens a transaction for the insert, but not for DDL.
                conn.exec_driver_sql("BEGIN")
            outdated.drop(conn)
            table.create(conn)
            conn.execute(sqlalchemy.insert(table), data)
        metadata.remove(outdated)
        create_unihan_table(UNIHAN_FIELDS, metadata)
        return

    table = create_unihan_table(UNIHAN_FIELDS, metadata)

    metadata.create_all(engine)
    with engine.connect() as conn:
        conn.execute(sqlalchemy.insert(table), data)
        conn.commit()


TABLE_NAME = "Unihan"


DEFAULT_COLUMNS = ["ucn", "char"]
DEFAULT_FIELDS = [f for c, f in UNIHAN_MANIFEST.items() if c == "Unihan"]


def is_bootstrapped(metadata: sqlalchemy.sql.schema.MetaData) -> bool:
    """Return True if cihai is correctly bootstrapped."""
    fields = UNIHAN_FIELDS + DEFAULT_COLUMNS
    if TABLE_NAME in metadata.tables:
        table = metadata.tables[TABLE_NAME]

        return set(fields) == {c.name for c in table.columns}
    return False


def create_unihan_table(
    columns: list[str],
    metadata: sqlalchemy.sql.schema.MetaData,
) -> sqlalchemy.sql.schema.Table:
    """Create table and return :class:`sqlalchemy.sql.schema.Table`.

    Parameters
    ----------
    columns : list
        columns for table, e.g. ``['kDefinition', 'kCantonese']``
    metadata : :class:`sqlalchemy.schema.MetaData`
        Instance of sqlalchemy metadata

    Returns
    -------
    :class:`sqlalchemy.schema.Table` :
        Newly created table with columns and index.
    """
    if TABLE_NAME not in metadata.tables:
        table = Table(TABLE_NAME, metadata)

        table.append_column(Column("char", String(12), primary_key=True))
        table.append_column(Column("ucn", String(12), primary_key=True))

        for column_name in columns:
            col = Column(column_name, String(256), nullable=True)
            table.append_column(col)

        return table
    return Table(TABLE_NAME, metadata)

"""Test bootstrapping of database."""

from __future__ import annotations

import typing as t

from cihai.core import Cihai
from cihai.data.unihan import bootstrap
from cihai.data.unihan.dataset import is_unihan_row

if t.TYPE_CHECKING:
    import pathlib


def test_reflect_db(
    tmpdb_file: pathlib.Path,
    unihan_options: dict[str, object],
) -> None:
    """Verify database reflection."""
    c = Cihai(config={"database": {"url": f"sqlite:///{tmpdb_file}"}})
    assert not c.unihan.is_bootstrapped
    bootstrap.bootstrap_unihan(c.sql.engine, c.sql.metadata, unihan_options)
    assert not hasattr(c.sql.base.classes, "Unihan")
    c.unihan.sql.reflect_db()
    assert hasattr(c.sql.base.classes, "Unihan")


def test_bootstrap_loads_kCihaiT(
    tmpdb_file: pathlib.Path,
    unihan_options: dict[str, object],
) -> None:
    """The default files include the one Unicode publishes kCihaiT in."""
    c = Cihai(config={"database": {"url": f"sqlite:///{tmpdb_file}"}})
    bootstrap.bootstrap_unihan(c.sql.engine, c.sql.metadata, unihan_options)
    c.unihan.sql.reflect_db()

    # U+3401	kCihaiT	37.103
    matches = c.unihan.reverse_char("37.103").all()

    assert [row.char for row in matches if is_unihan_row(row)] == ["\u3401"]

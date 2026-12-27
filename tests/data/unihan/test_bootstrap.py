"""Test bootstrapping of database."""

from __future__ import annotations

import typing as t
import zipfile

import pytest
import sqlalchemy
from sqlalchemy.exc import StatementError

from cihai.core import Cihai
from cihai.data.unihan import bootstrap
from cihai.data.unihan.dataset import UnihanVariants, VariantRow, is_unihan_row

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


def test_japanese_variants_link_old_and_new_forms(
    tmpdb_file: pathlib.Path,
    unihan_options: dict[str, object],
) -> None:
    """The variants plugin reads the Japanese fields in both directions."""
    c = Cihai(config={"database": {"url": f"sqlite:///{tmpdb_file}"}})
    c.unihan.bootstrap(unihan_options)
    c.unihan.add_plugin(UnihanVariants, "variants")

    def variants(char: str, field: str) -> list[str]:
        row = c.unihan.lookup_char(char).one()
        assert isinstance(row, VariantRow)
        return list(row.untagged_vars(field))

    # U+4E58	kJapaneseNewVariant	U+4E57
    assert variants("乘", "kJapaneseNewVariant") == ["乗"]
    # U+4E57	kJapaneseOldVariant	U+4E58
    assert variants("乗", "kJapaneseOldVariant") == ["乘"]
    # U+5F01	kJapaneseOldVariant	U+74E3 U+8FA8 U+8FAF
    assert variants("弁", "kJapaneseOldVariant") == ["瓣", "辨", "辯"]


def make_outdated_database(url: str, unihan_options: dict[str, object]) -> None:
    """Create a database with a retired field in place of a current one."""
    c = Cihai(config={"database": {"url": url}})
    c.unihan.bootstrap(unihan_options)
    with c.sql.engine.begin() as conn:
        conn.execute(
            sqlalchemy.text(
                'ALTER TABLE "Unihan" RENAME COLUMN "kZVariant" TO "kRetired"'
            )
        )
    c.sql.engine.dispose()


def test_bootstrap_rebuilds_outdated_database(
    tmpdb_file: pathlib.Path,
    zip_path: pathlib.Path,
    unihan_options: dict[str, object],
) -> None:
    """A database with other fields is rebuilt from a fresh download."""
    url = f"sqlite:///{tmpdb_file}"
    make_outdated_database(url, unihan_options)
    # A later release, while the first download is still in the cache.
    with zipfile.ZipFile(zip_path) as zf:
        release = {name: zf.read(name) for name in zf.namelist()}
    release["Unihan_Variants.txt"] += b"U+5B57\tkZVariant\tU+5B56\n"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for name, content in release.items():
            zf.writestr(name, content)

    c = Cihai(config={"database": {"url": url}})
    assert not c.unihan.is_bootstrapped
    c.unihan.bootstrap(unihan_options)

    assert c.unihan.is_bootstrapped
    assert [row.kZVariant for row in c.unihan.lookup_char("\u5b57")] == ["U+5B56"]
    assert Cihai(config={"database": {"url": url}}).unihan.is_bootstrapped


def test_failed_rebuild_keeps_outdated_database(
    tmpdb_file: pathlib.Path,
    unihan_options: dict[str, object],
) -> None:
    """A rebuild that stops partway leaves the old rows and stays pending."""
    url = f"sqlite:///{tmpdb_file}"
    make_outdated_database(url, unihan_options)

    c = Cihai(config={"database": {"url": url}})
    rows = c.unihan.reverse_char("U+").count()
    assert rows
    # Expanded values are lists and dicts, which the table cannot store.
    with pytest.raises(StatementError, match="INSERT INTO"):
        c.unihan.bootstrap({**unihan_options, "expand": True, "fields": ["kMandarin"]})

    assert not c.unihan.is_bootstrapped
    reopened = Cihai(config={"database": {"url": url}})
    assert not reopened.unihan.is_bootstrapped
    assert reopened.unihan.reverse_char("U+").count() == rows

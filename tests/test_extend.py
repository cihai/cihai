"""Extension tests for cihai."""

from __future__ import annotations

import typing as t

from cihai import extend
from cihai.core import Cihai
from cihai.data.unihan.dataset import Unihan, UnihanVariants, VariantRow, is_unihan_row

if t.TYPE_CHECKING:
    from collections.abc import Generator


class SimplestDataset(extend.Dataset):
    """Very terse dataset for cihai."""

    def a_method(self) -> str:
        """Return a string."""
        return "hi"


def test_add_dataset() -> None:
    """Test adding a dataset."""
    c = Cihai()
    c.add_dataset(SimplestDataset, namespace="simple")
    assert hasattr(c, "simple")
    assert isinstance(c.simple, extend.Dataset)

    simple = SimplestDataset()
    assert hasattr(simple, "a_method")
    assert callable(simple.a_method)
    assert simple.a_method() == "hi"


class SimplestSQLAlchemyDataset(extend.Dataset, extend.SQLAlchemyMixin):
    """Basic SQLAlchemy dataset for cihai."""

    def a_method(self) -> str:
        """Return a string."""
        return "hi"


def test_add_dataset_with_db() -> None:
    """Test adding dataset with SQLAlchemy to Cihai."""
    c = Cihai()
    c.add_dataset(SimplestSQLAlchemyDataset, namespace="simple")
    assert hasattr(c, "simple")
    assert isinstance(c.simple, extend.Dataset)

    s = SimplestSQLAlchemyDataset()
    assert hasattr(s, "a_method")
    assert callable(s.a_method)
    assert s.a_method() == "hi"

    assert hasattr(c, "sql")
    assert hasattr(c.simple, "sql")


def test_add_dataset_unihan(unihan_options: dict[str, object]) -> None:
    """Test adding UNIHAN dataset to Cihai."""
    c = Cihai()
    c.add_dataset(Unihan, namespace="unihan")
    assert hasattr(c, "unihan")
    assert isinstance(c.unihan, extend.Dataset)

    assert c.unihan.sql is not None

    c.unihan.bootstrap(options=unihan_options)
    U = c.sql.base.classes.Unihan

    first_glyph = (
        c.unihan.sql.session.query(U).filter(U.kDefinition.isnot(None)).first()
    )

    assert first_glyph is not None

    char = first_glyph.char
    kdef_query = c.unihan.lookup_char(char=char).first()
    assert is_unihan_row(kdef_query)
    assert kdef_query.kDefinition == first_glyph.kDefinition

    char_query = c.unihan.reverse_char(hints=[first_glyph.kDefinition]).first()
    assert is_unihan_row(char_query)

    assert char_query.char == char, "works with list of column value matches"

    reverse_query = c.unihan.reverse_char(hints=first_glyph.kDefinition).first()

    assert is_unihan_row(reverse_query)

    assert reverse_query.char == char, "works with strings"

    assert not isinstance(kdef_query, VariantRow)
    c.unihan.add_plugin(UnihanVariants, "variants")
    assert hasattr(c.unihan, "variants")

    def variant_list(
        field: str,
    ) -> Generator[tuple[VariantRow, list[str]], str, None]:
        for char in c.unihan.with_fields([field]):
            assert isinstance(char, VariantRow)
            yield (char, list(char.untagged_vars(field)))

    result = dict(variant_list("kZVariant"))

    assert len(result.values()) > 0
    assert len(result.keys()) > 0


def test_reflected_row_field_types() -> None:
    """Custom tables can store a number or a string under the same column name."""
    c = Cihai({"database": {"url": "sqlite:///:memory:"}})
    try:
        with c.sql.engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE Unihan (char PRIMARY KEY, kDefinition TEXT)"
            )
            connection.exec_driver_sql(
                "INSERT INTO Unihan VALUES ('字', NULL), (12, 'n')"
            )
        c.sql.reflect_db()

        glyph = c.unihan.lookup_char("字").one()
        assert is_unihan_row(glyph)
        assert glyph.kDefinition is None
        number = c.unihan.with_fields(["kDefinition"]).one()
        assert not is_unihan_row(number)
    finally:
        c.sql.session.close()
        c.sql.engine.dispose()

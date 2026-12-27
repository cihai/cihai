"""Module for UNIHAN Dataset for cihai."""

from __future__ import annotations

import typing as t
from collections.abc import Callable, Iterator

from sqlalchemy import or_
from sqlalchemy.ext.automap import AutomapBase
from sqlalchemy.orm import class_mapper
from sqlalchemy.sql.schema import Column

from cihai.conversion import parse_untagged, parse_vars
from cihai.extend import Dataset, DatasetPlugin, SQLAlchemyMixin

from . import bootstrap

if t.TYPE_CHECKING:
    from sqlalchemy.orm.query import Query
    from sqlalchemy.sql.schema import Table


class UnihanRow(t.Protocol):
    """Character and definition fields on rows from the bundled Unihan schema."""

    char: str
    kDefinition: str | None


def is_unihan_row(row: AutomapBase | None, /) -> t.TypeGuard[UnihanRow]:
    """Check the standard character and definition fields on a reflected row."""
    return isinstance(getattr(row, "char", None), str) and isinstance(
        getattr(row, "kDefinition", ...), str | None
    )


@t.runtime_checkable
class VariantRow(t.Protocol):
    """Row methods installed by the UnihanVariants plugin."""

    def tagged_vars(self, field: str, /) -> Iterator[tuple[str, str | None]]:
        """Yield variant characters and their source tags."""
        ...

    def untagged_vars(self, field: str, /) -> Iterator[str]:
        """Yield variant characters without their source tags."""
        ...


class Unihan(Dataset, SQLAlchemyMixin):
    """UNIHAN Dataset for cihai."""

    char: str
    kDefinition: str
    kTraditionalVariant: str
    kSimplifiedVariant: str
    tagged_vars: Callable[[str], Iterator[tuple[str, str | None]]]
    untagged_vars: Callable[[str], Iterator[t.Any]]

    def bootstrap(self, options: dict[str, object] | None = None) -> None:
        """Fetch, extract, import UNIHAN to DB, and initialize DB mapping.

        A database whose fields differ from this version's is rebuilt from a fresh
        download. If the rebuild fails, the old data stays in place.
        """
        if options is None:
            options = {}

        bootstrap.bootstrap_unihan(
            engine=self.sql.engine,
            metadata=self.sql.metadata,
            options=options,
        )
        self.sql.reflect_db()  # automap new table created during bootstrap

    def _row_model(self) -> type[AutomapBase]:
        model = self.sql.base.classes.Unihan
        if not issubclass(model, AutomapBase):
            msg = "Expected an automapped Unihan class"
            raise TypeError(msg)
        return model

    def lookup_char(self, char: str) -> Query[AutomapBase]:
        """Return character information from datasets.

        Parameters
        ----------
        char : str
            character / string to lookup

        Returns
        -------
        :class:`sqlalchemy.orm.query.Query` :
            list of matches
        """
        model = self._row_model()
        return self.sql.session.query(model).filter_by(char=char)

    def reverse_char(self, hints: str | list[str]) -> Query[AutomapBase]:
        """Return QuerySet of objects from SQLAlchemy of results.

        Parameters
        ----------
        hints : str | list[str]
            strings to lookup

        Returns
        -------
        :class:`sqlalchemy.orm.query.Query` :
            reverse matches
        """
        if isinstance(hints, str):
            hints = [hints]

        model = self._row_model()
        columns = class_mapper(model).local_table.columns
        return self.sql.session.query(model).filter(
            or_(*[column.contains(hint) for column in columns for hint in hints]),
        )

    def with_fields(self, fields: list[str]) -> Query[AutomapBase]:
        """Return list of characters with information for certain fields.

        Parameters
        ----------
        fields : list[str]
            fields for which information should be available

        Returns
        -------
        :class:`sqlalchemy.orm.query.Query` :
            list of matches
        """
        model = self._row_model()
        query = self.sql.session.query(model)
        for field in fields:
            query = query.filter(Column(field).isnot(None))
        return query

    @property
    def is_bootstrapped(self) -> bool:
        """Return True if UNIHAN and database is set up.

        False for a database whose fields differ from this version's, which
        :meth:`bootstrap` rebuilds.

        Returns
        -------
        bool :
            True if Unihan application fixture data installed.
        """
        return bootstrap.is_bootstrapped(self.sql.metadata)


class UnihanVariants(DatasetPlugin, SQLAlchemyMixin):
    """Support for CJK Variant lookups through UNIHAN dataset."""

    def bootstrap(self) -> None:
        """Map custom lookup for UNIHAN variants to Unihan SQLAlchemy table."""

        def tagged_vars(table: Table, col: str) -> Iterator[tuple[str, str | None]]:
            """Return a variant column as an iterator of (char, tag) tuples."""
            return parse_vars(getattr(table, col))

        def untagged_vars(table: Table, col: str) -> Iterator[t.Any]:
            """Return a variant column as an iterator of chars."""
            return parse_untagged(getattr(table, col))

        if hasattr(self.sql.base.classes, "Unihan"):
            self.sql.base.classes.Unihan.tagged_vars = tagged_vars
            self.sql.base.classes.Unihan.untagged_vars = untagged_vars

"""
Structural data models and components for tables.

This work is licensed under CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/

Author: Richard Foltyn
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from typing import Any

from .enums import Alignment


class HeadRow:
    """Class representing a single row in the table header."""

    def __init__(self, cells: Iterable[Any], ncol_head: int = 0) -> None:
        """
        Initialize a header row.

        Parameters
        ----------
        cells
            The cell items to populate the header row.
        ncol_head
            Optional offset for prepended row label columns.
        """
        self.__cells: list[HeadCell] = []
        self.ncol = 0

        if ncol_head > 0:
            self.__cells.append(HeadCell('', span=ncol_head, placeholder=True))
            self.ncol += ncol_head

        for c in cells:
            if not isinstance(c, HeadCell):
                c = HeadCell(text=c)
            self.ncol += c.span
            self.__cells.append(c)

    def __iter__(self) -> Iterator[HeadCell]:
        """
        Iterate over the header cells.

        Yields
        ------
        HeadCell
            The next header cell.
        """
        yield from self.__cells


class HeadCell:
    """Class representing a single cell in a header row."""

    def __init__(
        self,
        text: Any,
        span: int = 1,
        align: Alignment | str = Alignment.center,
        sep: bool | None = None,
        placeholder: bool = False,
    ) -> None:
        """
        Initialize a header cell.

        Parameters
        ----------
        text
            The text content of the cell.
        span
            The number of columns the cell spans.
        align
            Alignment of the text.
        sep
            Whether to show a bottom separator line under the cell.
        placeholder
            If True, this is an empty placeholder cell.
        """
        self.span = span
        self.align = Alignment.parse(align)
        self.placeholder = placeholder
        self.text = text

        if self.placeholder:
            self.text = ''

        # By default, only show bottom separator for cells spanning more than
        # one column
        self.sep = (sep is None and self.span > 1) or bool(sep)

    def __str__(self) -> str:
        """
        Return the string representation of the header cell.

        Returns
        -------
        The string representation.
        """
        return f"HCol('{self.text}', span={self.span}, align={self.align})"

    def __repr__(self) -> str:
        """
        Return the representation of the header cell.

        Returns
        -------
        The representation.
        """
        return self.__str__()


class Column:
    """Class representing a column definition in the table."""

    def __init__(
        self,
        align: Alignment | str,
        fmt: str,
        isnumeric: bool = True,
        coerce_text: bool = False,
        is_row_label: bool = False,
    ) -> None:
        """
        Initialize a column definition.

        Parameters
        ----------
        align
            Alignment for this column.
        fmt
            Format specifier string for formatting values.
        isnumeric
            If True, denotes a numeric column.
        coerce_text
            If True, convert values to strings before applying the format.
        is_row_label
            If True, this column contains row-label values.
        """
        self.fmt = fmt
        self.align = Alignment.parse(align)
        self.isnumeric = isnumeric
        self.coerce_text = coerce_text
        self.is_row_label = is_row_label

    def __str__(self) -> str:
        """
        Return the string representation of the column.

        Returns
        -------
        The string representation.
        """
        return f'Col({self.align:s}, {{{self.fmt:s}}})'

    def __repr__(self) -> str:
        """
        Return the representation of the column.

        Returns
        -------
        The representation.
        """
        return self.__str__()


class SubHeading:
    """Class that represents subheadings which span across all columns."""

    def __init__(
        self,
        text: Any,
        row: int,
        style: str | None = None,
        align: Alignment | str = Alignment.left,
        rule: bool | float | str | Iterable[bool | float | str | None] | None = None,
        spacing: str | Iterable[str] | None = None,
    ) -> None:
        """
        Create object representing a subheading.

        Parameters
        ----------
        text
            The text content of the subheading.
        row
            The index of the row before which the subheading is inserted.
        style
            Optional text style ('bold' or 'italic').
        align
            Optional text alignment.
        rule
            Width or flag of a horizontal line printed before/after the subheading.
        spacing
            Additional spacing. If a sequence is provided, the first element determines
            the additional spacing above, while the last element determines the spacing below.
            If a single string, it is interpreted as the spacing below.
        """
        self.text = text
        self.row = row
        self.style = style.lower() if style else None
        self.align = Alignment.parse(align)
        self.rule = rule
        self.spacing = spacing


class LineSpacing:
    """Class used to represent line spacings after specific rows."""

    def __init__(self, row: int, height: str | float) -> None:
        """
        Initialize a line spacing configuration.

        Parameters
        ----------
        row
            The row index after which the spacing is added.
        height
            The spacing height value.
        """
        self.row = row
        self.height = height

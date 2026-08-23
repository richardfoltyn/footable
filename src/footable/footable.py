"""
Main module containing the Table class.

This work is licensed under CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/

Author: Richard Foltyn
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
import io
from pathlib import Path
from typing import Any, TextIO
import warnings

import numpy as np

from .components import Column, HeadRow, LineSpacing, SubHeading
from .enums import Alignment
from .helpers import anything_to_list, anything_to_tuple
from .renderers import TeXFormat


class Table:
    """Class representing a table to be rendered."""

    def __init__(
        self,
        data: np.ndarray | Sequence[Any],
        header: Sequence[Any] | None = None,
        row_labels: np.ndarray | Sequence[Any] | None = None,
        fmt: Sequence[str] | str | None = None,
        float_fmt: str = 'g',
        str_fmt: str = 's',
        align: Alignment | str | Sequence[Any] | None = None,
        subheadings: Iterable[SubHeading] | SubHeading | None = None,
        linespacing: Iterable[LineSpacing] | LineSpacing | None = None,
        sep_after: int | Sequence[int] | np.ndarray | None = None,
        sep_every: int | None = None,
        sep: int | Sequence[int] | np.ndarray | None = None,
        output_fmt: object | None = None,
        nan_char: str | None = '--',
    ) -> None:
        """
        Create Table object with given properties.

        Parameters
        ----------
        data
            The 2D data array.
        header
            Header values.
        row_labels
            Row labels to prepend.
        fmt
            List of column-specific format strings or a single format string.
        float_fmt
            Default float format string.
        str_fmt
            Default string format string.
        align
            Column alignment specification.
        subheadings
            Iterable of SubHeading.
        linespacing
            Iterable of LineSpacing.
        sep_after
            Deprecated alias for `sep`. Values are interpreted as zero-based row
            indices.
        sep_every
            If not None, specifies the number of rows after which a
            horizontal rule should be inserted. Ignored if argument `sep` is
            not None.
        sep
            If not None, specifies the list of rows after which horizontal
            rules should be inserted. Overrides argument `sep_every`.
            Note: Values are interpreted as zero-based row indices.
        output_fmt
            Reserved for backward compatibility. Any non-None value is unsupported.
        nan_char
            If not None, character to insert into table cells whenever the
            underlying data element is floating point and np.isnan evaluates
            to true.

        Raises
        ------
        ValueError
            If a format specifier or a table dimension is invalid.
        NotImplementedError
            If `output_fmt` is not None.
        """
        self.data = np.atleast_2d(data)

        if self.data.ndim != 2 or 0 in self.data.shape:
            raise ValueError('Data must be a non-empty two-dimensional array')

        self.__header: list[HeadRow] = []
        self.ncol_data = self.data.shape[1]
        self.ncol_head = 0
        self.nrow = self.data.shape[0]

        # Consolidate horizontal rule arguments into a list of rows after
        # which separators should be inserted.
        if sep_after is not None:
            warnings.warn(
                "'sep_after' is deprecated; use 'sep' instead.",
                DeprecationWarning,
                stacklevel=2,
            )

        if sep is not None:
            sep = np.unique(sep)
        elif sep_every is not None:
            sep_every_int = int(sep_every)
            sep = np.arange(sep_every_int - 1, self.nrow, sep_every_int)
        elif sep_after is not None:
            sep = np.unique(sep_after)

        # kwargs passed to renderer
        self.kwargs: dict[str, Any] = {'sep': sep, 'nan_char': nan_char}

        # validate format arguments
        try:
            f'{{:{float_fmt:s}}}'.format(1.0)
        except ValueError:
            raise ValueError(f'Invalid float format specifier: {float_fmt}') from None

        try:
            f'{{:{str_fmt:s}}}'.format('a')
        except ValueError:
            raise ValueError(f'Invalid string format specifier: {str_fmt}') from None

        if row_labels is not None:
            if not isinstance(row_labels, (list, tuple, np.ndarray)):
                row_labels = [row_labels] * self.nrow
            if not isinstance(row_labels, np.ndarray):
                row_labels = np.atleast_1d(np.array(row_labels))

            # Ensure that row labels are a 2d-array; if fewer than 2 dims are
            # provided, assume that row labels should be rendered as single
            # column.
            if row_labels.ndim < 2:
                row_labels = np.reshape(row_labels, (-1, 1))

            if row_labels.shape[0] != self.nrow:
                if row_labels.shape[1] == self.nrow:
                    row_labels = row_labels.T
                else:
                    m = 'Row label and data have non-conformable shape'
                    raise ValueError(m)

            self.ncol_head = row_labels.shape[1]
            row_labels = np.array(row_labels, dtype=object)
            self.data = np.hstack((row_labels, self.data))

        self.row_head = row_labels
        self.ncol = self.ncol_head + self.ncol_data

        if header is not None:
            if not isinstance(header, list):
                header = anything_to_list(header, force=True)
            self.append_header(header)

        # column alignment, both header and data
        if align is not None:
            align_lst = anything_to_list(align, force=True)
            # Attempt to parse alignment values
            align_parsed = [Alignment.parse(x) for x in align_lst]

            # Got only one value, this must be for data columns. Project to
            # all other data columns and add alignment for row labels if
            # required.
            if len(align_parsed) == 1:
                align_parsed = ['l'] * self.ncol_head + align_parsed * self.ncol_data

            # align list has length of col(data) > 1, or some other length.
            # Try adding alignment for row labels have alignment values for
            # all columns.
            if len(align_parsed) == self.ncol_data and self.ncol_head > 0:
                align_parsed = ['l'] * self.ncol_head + align_parsed

            if len(align_parsed) != self.ncol:
                raise ValueError('Alignment length not compatible with data array')
        else:
            align_parsed = ['l'] * self.ncol_head + ['r'] * self.ncol_data

        # Data column formatting
        if fmt is not None:
            fmt_lst = anything_to_list(fmt, force=True)

            if len(fmt_lst) == 1:
                fmt_lst = fmt_lst * self.ncol_data

            # We are missing formatting for row labels, so infer these from data
            # types.
            if len(fmt_lst) == self.ncol_data and self.ncol_head > 0:
                isreal_lbl = [np.isreal(x) for x in self.data[0, : self.ncol_head]]
                fmt_lbl = list(np.where(isreal_lbl, float_fmt, str_fmt))
                fmt_lst = fmt_lbl + fmt_lst

            if len(fmt_lst) != self.ncol:
                raise ValueError('Format length not compatible with data array')
        else:
            # Infer default formatting from column data types for both row label
            # and data columns.
            isreal_cols = [np.isreal(x) for x in self.data[0]]
            fmt_lst = list(np.where(isreal_cols, float_fmt, str_fmt))

        if len(fmt_lst) != self.ncol:
            raise ValueError('Format length not compatible with data array')
        if len(align_parsed) != self.ncol:
            raise ValueError('Alignment length not compatible with data array')

        nrow, ncol = self.data.shape
        isreal_data = [
            all(np.isreal(self.data[i, j]) for i in range(nrow)) for j in range(ncol)
        ]
        self.columns = [
            Column(align=a, fmt=f, isnumeric=ir)
            for a, f, ir in zip(align_parsed, fmt_lst, isreal_data, strict=True)
        ]

        if output_fmt is not None:
            raise NotImplementedError(f'Output format {output_fmt} not implemented.')
        self.renderer = TeXFormat(booktabs=True)

        self.subheadings = anything_to_list(subheadings, force=True)
        self.linespacing = anything_to_list(linespacing, force=True)

    def render(self, file: str | Path | TextIO) -> None:
        """
        Render the table to a file or file-like object.

        Parameters
        ----------
        file
            The file path or open text file object to write the rendered table to.
        """
        for hr in self.__header:
            if hr.ncol != self.ncol:
                raise ValueError('Number of header and data columns do not match!')

        if isinstance(file, (str, Path)):
            path_obj = Path(file)
            with path_obj.open('w', encoding='utf-8') as f:
                self.renderer.render(
                    self.data,
                    self.__header,
                    self.columns,
                    f,
                    subheadings=self.subheadings,
                    linespacing=self.linespacing,
                    **self.kwargs,
                )
        else:
            self.renderer.render(
                self.data,
                self.__header,
                self.columns,
                file,
                subheadings=self.subheadings,
                linespacing=self.linespacing,
                **self.kwargs,
            )

    def __str__(self) -> str:
        """
        Return the string representation of the table.

        Returns
        -------
        The rendered table as a string.
        """
        s = io.StringIO()
        self.render(s)

        return s.getvalue()

    def append_header(self, header: list[Any]) -> None:
        """
        Append a header row to the table.

        Parameters
        ----------
        header
            List of header values.

        Raises
        ------
        ValueError
            If the number of header and data columns differs.
        """
        h = HeadRow(header)

        # Try again, accounting for possibly omitted Row label columns
        if h.ncol != self.ncol and self.ncol_head > 0:
            h = HeadRow(header, self.ncol_head)

        if h.ncol != self.ncol:
            raise ValueError('Number of header and data columns do not match!')

        self.__header.append(h)

    def add_subheading(self, sh: SubHeading | Iterable[SubHeading]) -> None:
        """
        Add subheadings to the table.

        Parameters
        ----------
        sh
            Subheading or iterable of Subheading instances.
        """
        items = anything_to_tuple(sh, force=True)

        if self.subheadings is not None:
            self.subheadings.extend(items)
        else:
            self.subheadings = list(items)

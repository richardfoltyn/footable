"""Public :class:`Table` facade for normalization and rendering.

Author: Richard Foltyn
"""

from collections.abc import Iterable, Sequence
import io
from pathlib import Path
from typing import Any, TextIO

import numpy as np

from ._builder import build_table_model, make_header_row, normalize_subheading
from ._input import TableData, adapt_input
from .components import LineSpacing, SubHeading
from .content import RawTeX
from .enums import Alignment
from .helpers import anything_to_tuple
from .renderers import OutputFormat, TeXFormat


class Table:
    """A backend-neutral table facade."""

    def __init__(
        self,
        data: TableData,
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
        nan_char: str | RawTeX | None = '--',
    ) -> None:
        """
        Create a table from array-like data or a pandas DataFrame.

        Parameters
        ----------
        data
            Nonempty array-like table data. One-dimensional input is one row.
        header
            Explicit header values, replacing adapter-inferred headers.
        row_labels
            Explicit row labels, replacing adapter-inferred labels.
        fmt
            Column format specifications or one body-column specification.
        float_fmt
            Default format specification for numeric values.
        str_fmt
            Default format specification for nonnumeric values.
        align
            Column alignment specifications.
        subheadings
            Subheadings inserted before selected body rows.
        linespacing
            Additional spacing inserted after selected body rows.
        sep_after
            Deprecated alias for ``sep``.
        sep_every
            Positive number of rows in each separator group.
        sep
            Zero-based row indices after which separators are inserted.
        output_fmt
            Renderer instance. ``None`` selects :class:`TeXFormat`.
        nan_char
            Replacement content for missing values. ``None`` displays ``nan``.

        Raises
        ------
        ValueError
            If table dimensions or formatting settings are invalid.
        NotImplementedError
            If ``output_fmt`` does not implement the renderer contract.
        """
        adapted = adapt_input(data)
        self._model = build_table_model(
            adapted,
            header,
            row_labels,
            fmt,
            float_fmt,
            str_fmt,
            align,
            subheadings,
            linespacing,
            sep_after,
            sep_every,
            sep,
            nan_char,
        )

        if output_fmt is None:
            self.renderer: OutputFormat = TeXFormat(booktabs=True)
        elif (
            not isinstance(output_fmt, type)
            and isinstance(output_fmt, OutputFormat)
            and callable(output_fmt.render)
        ):
            self.renderer = output_fmt
        else:
            raise NotImplementedError(f'Output format {output_fmt} not implemented.')

        self.data = self._model.data
        self.row_head = self._model.row_labels
        self.nrow = self._model.nrow
        self.ncol = self._model.ncol
        self.ncol_data = self._model.ncol_data
        self.ncol_head = self._model.ncol_head
        self.columns = self._model.columns
        self.subheadings = self._model.subheadings
        self.linespacing = self._model.linespacing

    def render(self, file: str | Path | TextIO) -> None:
        """
        Render the table and write it once to a path or text stream.

        Parameters
        ----------
        file
            Output path or open text stream.

        Raises
        ------
        ValueError
            If the model is structurally invalid or rendering fails validation.
        """
        self._validate_model()
        text = self.renderer.render(self._model)
        if isinstance(file, (str, Path)):
            Path(file).write_text(text, encoding='utf-8')
        else:
            file.write(text)

    def __str__(self) -> str:
        """
        Render the complete table as text.

        Returns
        -------
        Complete renderer output.
        """
        stream = io.StringIO()
        self.render(stream)
        return stream.getvalue()

    def append_header(self, header: list[Any]) -> None:
        """
        Append one validated header row.

        Parameters
        ----------
        header
            Header cells or values.

        Raises
        ------
        ValueError
            If the total header span does not match the rendered table width.
        """
        row = make_header_row(header, self.ncol, self.ncol_head)
        self._model.headers.append(row)

    def add_subheading(self, sh: SubHeading | Iterable[SubHeading]) -> None:
        """
        Add one or more subheadings while preserving caller order.

        Parameters
        ----------
        sh
            Subheading or iterable of subheadings.
        """
        items = anything_to_tuple(sh, force=True)
        for item in items:
            self.subheadings.append(item)
            normalized = normalize_subheading(item)
            self._model.subheadings_by_row.setdefault(normalized.row, []).append(
                normalized
            )

    def _validate_model(self) -> None:
        """
        Validate structural invariants that may change after construction.

        Raises
        ------
        ValueError
            If a header row no longer matches the rendered table width.
        """
        for row in self._model.headers:
            if row.ncol != self.ncol:
                raise ValueError('Number of header and data columns do not match!')

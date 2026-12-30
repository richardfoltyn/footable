"""Normalization routines used to construct the internal table model.

Author: Richard Foltyn
"""

from collections.abc import Iterable, Sequence
from numbers import Integral
from typing import Any
import warnings

import numpy as np

from ._formatting import is_missing, is_real_number
from ._model import AdaptedInput, NormalizedSubHeading, TableModel
from .components import Column, HeadCell, HeadRow, LineSpacing, SubHeading
from .content import RawTeX
from .enums import Alignment
from .helpers import anything_to_list, anything_to_tuple


def build_table_model(
    adapted: AdaptedInput,
    header: Sequence[Any] | None,
    row_labels: np.ndarray | Sequence[Any] | None,
    fmt: Sequence[str] | str | None,
    float_fmt: str,
    str_fmt: str,
    align: Alignment | str | Sequence[Any] | None,
    subheadings: Iterable[SubHeading] | SubHeading | None,
    linespacing: Iterable[LineSpacing] | LineSpacing | None,
    sep_after: int | Sequence[int] | np.ndarray | None,
    sep_every: int | None,
    sep: int | Sequence[int] | np.ndarray | None,
    nan_char: str | RawTeX | None,
) -> TableModel:
    """
    Build a normalized model from adapted input and constructor arguments.

    Parameters
    ----------
    adapted
        Values and metadata returned by the selected input adapter.
    header
        Explicit header values, if supplied.
    row_labels
        Explicit row labels, if supplied.
    fmt
        Explicit body or rendered-column format specifications.
    float_fmt
        Default numeric format specification.
    str_fmt
        Default nonnumeric format specification.
    align
        Body or rendered-column alignment specifications.
    subheadings
        Public subheading annotations.
    linespacing
        Public line-spacing annotations.
    sep_after
        Deprecated explicit separator indexes.
    sep_every
        Periodic separator interval.
    sep
        Explicit separator indexes.
    nan_char
        Replacement content for missing values.

    Returns
    -------
    Complete normalized table model.

    Raises
    ------
    ValueError
        If dimensions, formats, alignments, headers, or separators are invalid.
    """
    body = np.asarray(adapted.body, dtype=object)
    if body.ndim != 2 or 0 in body.shape:
        raise ValueError('Data must be a non-empty two-dimensional array')

    nrow, ncol_data = body.shape
    labels_explicit = row_labels is not None
    labels_input = row_labels if labels_explicit else adapted.row_labels
    labels = _normalize_row_labels(labels_input, nrow)
    ncol_head = 0 if labels is None else labels.shape[1]
    data = body if labels is None else np.hstack((labels, body), dtype=object)
    ncol = ncol_head + ncol_data

    _validate_default_formats(float_fmt, str_fmt)
    numeric = _classify_columns(data, adapted.dtype_hints, ncol_head)
    columns = _build_columns(
        numeric,
        ncol_data,
        ncol_head,
        fmt,
        float_fmt,
        str_fmt,
        align,
    )
    headers = _build_headers(
        adapted,
        header,
        ncol,
        ncol_head,
        labels_explicit,
    )
    separators = _normalize_separators(
        nrow,
        sep=sep,
        sep_every=sep_every,
        sep_after=sep_after,
    )
    subheading_items = anything_to_list(subheadings, force=True)
    spacing_items = anything_to_list(linespacing, force=True)
    subheadings_by_row = _index_subheadings(subheading_items)
    linespacing_by_row = _index_linespacing(spacing_items)

    return TableModel(
        body=body,
        row_labels=labels,
        data=data,
        headers=headers,
        columns=columns,
        separators=separators,
        subheadings=subheading_items,
        linespacing=spacing_items,
        subheadings_by_row=subheadings_by_row,
        linespacing_by_row=linespacing_by_row,
        nan_char=nan_char,
        nrow=nrow,
        ncol=ncol,
        ncol_data=ncol_data,
        ncol_head=ncol_head,
    )


def make_header_row(header: Sequence[Any], ncol: int, ncol_head: int) -> HeadRow:
    """
    Build and validate one caller-supplied header row.

    Parameters
    ----------
    header
        Header cells or content values.
    ncol
        Required rendered width.
    ncol_head
        Number of row-label columns that may need a placeholder.

    Returns
    -------
    Validated header row.

    Raises
    ------
    ValueError
        If the header span does not match ``ncol``.
    """
    row = HeadRow(header)
    if row.ncol != ncol and ncol_head > 0:
        row = HeadRow(header, ncol_head)
    if row.ncol != ncol:
        raise ValueError('Number of header and data columns do not match!')
    return row


def normalize_subheading(subheading: SubHeading) -> NormalizedSubHeading:
    """
    Expand a public subheading into explicit semantic fields.

    Parameters
    ----------
    subheading
        Public subheading annotation.

    Returns
    -------
    Subheading with explicit rule and spacing fields.
    """
    rules = anything_to_tuple(subheading.rule, force=True)
    spacing = anything_to_tuple(subheading.spacing, force=True)
    rule_above = rules[0] if rules else None
    rule_below = rules[-1] if len(rules) > 1 else None
    spacing_above = str(spacing[0]) if len(spacing) > 1 else None
    spacing_below = str(spacing[-1]) if spacing else None
    return NormalizedSubHeading(
        content=subheading.text,
        row=subheading.row,
        style=subheading.style,
        align=subheading.align,
        rule_above=rule_above,
        rule_below=rule_below,
        spacing_above=spacing_above,
        spacing_below=spacing_below,
    )


def _normalize_row_labels(
    row_labels: np.ndarray | Sequence[Any] | Any | None,
    nrow: int,
) -> np.ndarray | None:
    """
    Normalize row labels into an object-valued two-dimensional array.

    Parameters
    ----------
    row_labels
        Scalar, one-dimensional, or two-dimensional row labels.
    nrow
        Required number of label rows.

    Returns
    -------
    Normalized labels, or ``None`` when labels were not supplied.

    Raises
    ------
    ValueError
        If the label shape cannot conform to ``nrow``.
    """
    if row_labels is None:
        return None
    if not isinstance(row_labels, (list, tuple, np.ndarray)):
        row_labels = [row_labels] * nrow
    labels = np.asarray(row_labels, dtype=object)
    labels = np.atleast_1d(labels)
    if labels.ndim < 2:
        labels = labels.reshape(-1, 1)
    if labels.ndim != 2:
        raise ValueError('Row label and data have non-conformable shape')
    if labels.shape[0] != nrow:
        if labels.shape[1] == nrow:
            labels = labels.T
        else:
            raise ValueError('Row label and data have non-conformable shape')
    return np.asarray(labels, dtype=object)


def _validate_default_formats(float_fmt: str, str_fmt: str) -> None:
    """
    Validate the two inferred format specifications eagerly.

    Parameters
    ----------
    float_fmt
        Default numeric format specification.
    str_fmt
        Default nonnumeric format specification.

    Raises
    ------
    ValueError
        If either specification is invalid for its default scalar type.
    """
    try:
        format(1.0, float_fmt)
    except ValueError:
        raise ValueError(f'Invalid float format specifier: {float_fmt}') from None
    try:
        format('a', str_fmt)
    except ValueError:
        raise ValueError(f'Invalid string format specifier: {str_fmt}') from None


def _classify_columns(
    data: np.ndarray,
    dtype_hints: Sequence[bool | None],
    ncol_head: int,
) -> list[bool]:
    """
    Classify complete columns without coercing values to floating point.

    Parameters
    ----------
    data
        Complete rendered values, including row labels.
    dtype_hints
        Numeric classification hints for body columns.
    ncol_head
        Number of leading row-label columns.

    Returns
    -------
    Numeric classification for every rendered column.
    """
    hints = [None] * ncol_head + list(dtype_hints)
    if len(hints) < data.shape[1]:
        hints.extend([None] * (data.shape[1] - len(hints)))

    result: list[bool] = []
    for j in range(data.shape[1]):
        values = [value for value in data[:, j] if not is_missing(value)]
        if hints[j] is False:
            result.append(False)
        elif values:
            result.append(all(is_real_number(value) for value in values))
        else:
            result.append(hints[j] is True)
    return result


def _build_columns(
    numeric: Sequence[bool],
    ncol_data: int,
    ncol_head: int,
    fmt: Sequence[str] | str | None,
    float_fmt: str,
    str_fmt: str,
    align: Alignment | str | Sequence[Any] | None,
) -> list[Column]:
    """
    Project alignment and format settings onto every rendered column.

    Parameters
    ----------
    numeric
        Numeric classification for every rendered column.
    ncol_data
        Number of body columns.
    ncol_head
        Number of row-label columns.
    fmt
        Explicit format specifications, if supplied.
    float_fmt
        Default numeric format specification.
    str_fmt
        Default nonnumeric format specification.
    align
        Explicit alignment specifications, if supplied.

    Returns
    -------
    Specification for every rendered column.

    Raises
    ------
    ValueError
        If format or alignment counts do not match the table width.
    """
    ncol = ncol_head + ncol_data
    alignments = _normalize_alignment(align, ncol_data, ncol_head)

    inferred = fmt is None
    inferred_columns = [True] * ncol
    if fmt is None:
        formats = [float_fmt if value else str_fmt for value in numeric]
    else:
        formats = anything_to_list(fmt, force=True)
        if len(formats) == 1:
            formats *= ncol_data
        if len(formats) == ncol_data and ncol_head > 0:
            label_formats = [
                float_fmt if value else str_fmt for value in numeric[:ncol_head]
            ]
            formats = label_formats + formats
            inferred_columns = [True] * ncol_head + [False] * ncol_data
        else:
            inferred_columns = [False] * ncol
        if len(formats) != ncol:
            raise ValueError('Format length not compatible with data array')

    return [
        Column(
            align=alignment,
            fmt=column_fmt,
            isnumeric=isnumeric,
            coerce_text=(inferred or inferred_column) and not isnumeric,
            is_row_label=index < ncol_head,
        )
        for index, (alignment, column_fmt, isnumeric, inferred_column) in enumerate(
            zip(
                alignments,
                formats,
                numeric,
                inferred_columns,
                strict=True,
            )
        )
    ]


def _normalize_alignment(
    align: Alignment | str | Sequence[Any] | None,
    ncol_data: int,
    ncol_head: int,
) -> list[Alignment]:
    """
    Project caller alignment onto row-label and body columns.

    Parameters
    ----------
    align
        Explicit alignment specifications, if supplied.
    ncol_data
        Number of body columns.
    ncol_head
        Number of row-label columns.

    Returns
    -------
    Parsed alignment for every rendered column.

    Raises
    ------
    ValueError
        If alignment values are invalid or their count is incompatible.
    TypeError
        If an alignment value has an unsupported type.
    """
    ncol = ncol_head + ncol_data
    if align is None:
        return [Alignment.left] * ncol_head + [Alignment.right] * ncol_data

    values = anything_to_list(align, force=True)
    parsed = [Alignment.parse(value) for value in values]
    if len(parsed) == 1:
        parsed = [Alignment.left] * ncol_head + parsed * ncol_data
    if len(parsed) == ncol_data and ncol_head > 0:
        parsed = [Alignment.left] * ncol_head + parsed
    if len(parsed) != ncol:
        raise ValueError('Alignment length not compatible with data array')
    return parsed


def _build_headers(
    adapted: AdaptedInput,
    header: Sequence[Any] | None,
    ncol: int,
    ncol_head: int,
    labels_explicit: bool,
) -> list[HeadRow]:
    """
    Resolve explicit or adapter-inferred header rows.

    Parameters
    ----------
    adapted
        Values and metadata returned by the selected input adapter.
    header
        Explicit header values, if supplied.
    ncol
        Required rendered width.
    ncol_head
        Number of row-label columns.
    labels_explicit
        Whether explicit row labels replaced adapter-inferred labels.

    Returns
    -------
    Validated normalized header rows.

    Raises
    ------
    ValueError
        If a header span does not match ``ncol``.
    """
    if header is not None:
        values = anything_to_list(header, force=True)
        return [make_header_row(values, ncol, ncol_head)]
    if not adapted.headers:
        return []

    if labels_explicit:
        row_header: list[Any] = [''] * ncol_head
    else:
        row_header = list(adapted.row_header)
        row_header.extend([''] * (ncol_head - len(row_header)))

    rows: list[HeadRow] = []
    for cells in adapted.headers:
        prefix = [
            HeadCell(value, placeholder=value == '') for value in row_header[:ncol_head]
        ]
        row = HeadRow([*prefix, *cells])
        if row.ncol != ncol:
            raise ValueError('Number of header and data columns do not match!')
        rows.append(row)
    return rows


def _normalize_separators(
    nrow: int,
    *,
    sep: int | Sequence[int] | np.ndarray | None,
    sep_every: int | None,
    sep_after: int | Sequence[int] | np.ndarray | None,
) -> frozenset[int]:
    """
    Resolve separator aliases and precedence into row-index membership.

    Parameters
    ----------
    nrow
        Number of body rows.
    sep
        Explicit separator indexes.
    sep_every
        Periodic separator interval.
    sep_after
        Deprecated explicit separator indexes.

    Returns
    -------
    Unique zero-based body row indexes after which separators are requested.

    Raises
    ------
    ValueError
        If ``sep_every`` is not a positive integer.
    """
    if sep_after is not None:
        warnings.warn(
            "'sep_after' is deprecated; use 'sep' instead.",
            DeprecationWarning,
            stacklevel=3,
        )

    if sep is not None:
        values = np.atleast_1d(sep)
    elif sep_every is not None:
        if isinstance(sep_every, bool) or not isinstance(sep_every, Integral):
            raise ValueError('sep_every must be a positive integer')
        if sep_every <= 0:
            raise ValueError('sep_every must be a positive integer')
        values = np.arange(sep_every - 1, nrow, sep_every)
    elif sep_after is not None:
        values = np.atleast_1d(sep_after)
    else:
        values = np.array([], dtype=int)
    return frozenset(int(value) for value in values)


def _index_subheadings(
    subheadings: Sequence[SubHeading],
) -> dict[int, list[NormalizedSubHeading]]:
    """
    Index normalized subheadings by insertion row in caller order.

    Parameters
    ----------
    subheadings
        Public subheading annotations.

    Returns
    -------
    Normalized subheadings grouped by insertion row.
    """
    result: dict[int, list[NormalizedSubHeading]] = {}
    for subheading in subheadings:
        normalized = normalize_subheading(subheading)
        result.setdefault(normalized.row, []).append(normalized)
    return result


def _index_linespacing(
    linespacing: Sequence[LineSpacing],
) -> dict[int, list[LineSpacing]]:
    """
    Index line-spacing annotations by body row.

    Parameters
    ----------
    linespacing
        Public line-spacing annotations.

    Returns
    -------
    Line-spacing annotations grouped by body row.
    """
    result: dict[int, list[LineSpacing]] = {}
    for spacing in linespacing:
        result.setdefault(spacing.row, []).append(spacing)
    return result

"""Private normalized models shared by table builders and renderers.

Author: Richard Foltyn
"""

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .components import Column, HeadRow, LineSpacing, SubHeading
from .content import RawTeX
from .enums import Alignment


class _MissingValue:
    """Marker for missing values normalized by an input adapter."""


MISSING = _MissingValue()


@dataclass(slots=True)
class AdaptedInput:
    """
    Store values and optional metadata produced by an input adapter.

    Attributes
    ----------
    body
        Two-dimensional body values in object storage.
    headers
        Adapter-inferred header rows before row-label cells are added.
    row_labels
        Adapter-inferred row-label columns, if present.
    row_header
        Header content corresponding to inferred row-label columns.
    dtype_hints
        Per-body-column numeric classification hints. ``None`` requests scalar
        inspection.
    """

    body: np.ndarray
    headers: list[list[Any]] = field(default_factory=list)
    row_labels: np.ndarray | None = None
    row_header: list[Any] = field(default_factory=list)
    dtype_hints: list[bool | None] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class FormattedCell:
    """
    Store the backend-neutral result of formatting one value.

    Attributes
    ----------
    text
        Plain display text.
    tex_override
        Trusted TeX to use instead of encoding ``text``.
    negative
        Whether the original value was a negative real number.
    missing
        Whether the original value was missing.
    """

    text: str
    tex_override: str | None = None
    negative: bool = False
    missing: bool = False


@dataclass(frozen=True, slots=True)
class NormalizedSubHeading:
    """
    Store a subheading with explicit rules and two-sided spacing.

    Attributes
    ----------
    content
        Plain or backend-specific semantic content.
    row
        Body row before which the subheading is inserted.
    style
        Optional normalized font style.
    align
        Subheading alignment.
    rule_above
        Rule specification above the subheading.
    rule_below
        Rule specification below the subheading.
    spacing_above
        Spacing hint above the subheading.
    spacing_below
        Spacing hint below the subheading.
    """

    content: Any
    row: int
    style: str | None
    align: Alignment
    rule_above: bool | float | str | None
    rule_below: bool | float | str | None
    spacing_above: str | None
    spacing_below: str | None


@dataclass(slots=True)
class TableModel:
    """
    Store the complete renderer-independent table representation.

    Attributes
    ----------
    body
        Body values without row-label columns.
    row_labels
        Row-label values, if present.
    data
        Complete rendered values with row-label columns prepended.
    headers
        Normalized header rows.
    columns
        Specification for every rendered column.
    separators
        Body row indexes after which rules are requested.
    subheadings
        Public compatibility view of subheading objects.
    linespacing
        Public compatibility view of line-spacing objects.
    subheadings_by_row
        Normalized subheadings indexed by insertion row.
    linespacing_by_row
        Line-spacing objects indexed by body row.
    nan_char
        Replacement content for missing values.
    nrow
        Number of body rows.
    ncol
        Number of rendered columns.
    ncol_data
        Number of body columns.
    ncol_head
        Number of row-label columns.
    """

    body: np.ndarray
    row_labels: np.ndarray | None
    data: np.ndarray
    headers: list[HeadRow]
    columns: list[Column]
    separators: frozenset[int]
    subheadings: list[SubHeading]
    linespacing: list[LineSpacing]
    subheadings_by_row: dict[int, list[NormalizedSubHeading]]
    linespacing_by_row: dict[int, list[LineSpacing]]
    nan_char: str | RawTeX | None
    nrow: int
    ncol: int
    ncol_data: int
    ncol_head: int

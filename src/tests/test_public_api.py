"""Tests for the supported package-level API.

Author: Richard Foltyn
"""

import inspect

import pytest

import footable as ft
from footable import Alignment, HeadCell, LineSpacing, RawTeX, SubHeading, Table


def test_package_exports() -> None:
    """Expose only the supported package-level API."""
    assert ft.__all__ == [
        'Alignment',
        'HeadCell',
        'LineSpacing',
        'RawTeX',
        'SubHeading',
        'Table',
    ]
    assert not hasattr(ft, 'TeXFormat')


def test_raw_tex_is_immutable_semantic_content() -> None:
    """Expose raw TeX without making it an ordinary string."""
    value = RawTeX(r'$R^2$', fallback='R squared')

    assert value.text == r'$R^2$'
    assert value.fallback == 'R squared'
    assert not isinstance(value, str)
    with pytest.raises(AttributeError):
        value.text = 'changed'  # type: ignore


def test_public_signatures() -> None:
    """Keep public parameter names and ordering stable."""
    table_params = inspect.signature(Table).parameters
    assert list(table_params) == [
        'data',
        'header',
        'row_labels',
        'fmt',
        'float_fmt',
        'str_fmt',
        'align',
        'subheadings',
        'linespacing',
        'sep_after',
        'sep_every',
        'sep',
        'output_fmt',
        'nan_char',
    ]
    assert table_params['sep_after'].default is None
    assert table_params['output_fmt'].default is None
    assert table_params['nan_char'].default == '--'

    subheading_params = inspect.signature(SubHeading).parameters
    assert list(subheading_params) == [
        'text',
        'row',
        'style',
        'align',
        'rule',
        'spacing',
    ]


@pytest.mark.parametrize(
    ('value', 'expected'),
    [
        (Alignment.left, Alignment.left),
        ('l', Alignment.left),
        ('left', Alignment.left),
        ('c', Alignment.center),
        ('center', Alignment.center),
        ('r', Alignment.right),
        ('right', Alignment.right),
        (1, Alignment.left),
        (2, Alignment.center),
        (3, Alignment.right),
    ],
)
def test_parse_valid_alignment(
    value: Alignment | str | int, expected: Alignment
) -> None:
    """Parse all supported alignment representations."""
    assert Alignment.parse(value) is expected


@pytest.mark.parametrize('value', ['', 'x', 'Left'])
def test_reject_invalid_alignment_string(value: str) -> None:
    """Reject invalid alignment strings consistently."""
    with pytest.raises(ValueError):
        Alignment.parse(value)


def test_reject_invalid_alignment_value() -> None:
    """Distinguish invalid enum values from unsupported input types."""
    with pytest.raises(ValueError):
        Alignment.parse(4)
    with pytest.raises(TypeError):
        Alignment.parse(None)  # type: ignore


@pytest.mark.parametrize(
    ('alignment', 'expected'),
    [
        (Alignment.left, 'l'),
        (Alignment.center, 'c'),
        (Alignment.right, 'r'),
    ],
)
def test_format_alignment(alignment: Alignment, expected: str) -> None:
    """Format alignments using their one-character representation."""
    assert str(alignment) == expected


def test_head_cell_defaults_and_representation() -> None:
    """Preserve default header-cell state and representations."""
    cell = HeadCell('Heading')

    assert cell.text == 'Heading'
    assert cell.span == 1
    assert cell.align is Alignment.center
    assert cell.placeholder is False
    assert cell.sep is False
    assert str(cell) == "HCol('Heading', span=1, align=c)"
    assert repr(cell) == str(cell)


def test_head_cell_span_separator_and_placeholder() -> None:
    """Infer span separators and blank placeholder cells."""
    assert HeadCell('Grouped', span=2).sep is True
    assert HeadCell('Grouped', span=2, sep=False).sep is False
    assert HeadCell('Single', sep=True).sep is True

    placeholder = HeadCell('ignored', span=2, align='r', placeholder=True)
    assert placeholder.text == ''
    assert placeholder.span == 2
    assert placeholder.align is Alignment.right
    assert placeholder.placeholder is True


def test_subheading_state() -> None:
    """Store and normalize supported subheading options."""
    subheading = SubHeading(
        'Section',
        row=2,
        style='BOLD',
        align='c',
        rule=0.4,
        spacing=('1ex', '2ex'),
    )

    assert subheading.text == 'Section'
    assert subheading.row == 2
    assert subheading.style == 'bold'
    assert subheading.align is Alignment.center
    assert subheading.rule == 0.4
    assert subheading.spacing == ('1ex', '2ex')


def test_line_spacing_state() -> None:
    """Store line-spacing row and height values."""
    spacing = LineSpacing(row=3, height='0.5ex')

    assert spacing.row == 3
    assert spacing.height == '0.5ex'

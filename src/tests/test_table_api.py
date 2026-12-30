"""Tests for the public table construction and rendering API.

Author: Richard Foltyn
"""

import io
from pathlib import Path

import numpy as np
import pytest

from footable import Alignment, LineSpacing, RawTeX, SubHeading, Table


def test_normalize_one_dimensional_data() -> None:
    """Interpret one-dimensional data as a single table row."""
    table = Table([1, 2, 3])

    assert table.data.shape == (1, 3)
    assert table.nrow == 1
    assert table.ncol_data == 3
    assert table.ncol_head == 0
    assert table.ncol == 3
    assert table.row_head is None
    assert str(table).startswith(r'\begin{tabular}{rrr}')


@pytest.mark.parametrize(
    'data',
    [
        np.empty((0, 1)),
        np.empty((1, 0)),
        np.empty((1, 1, 1)),
    ],
)
def test_reject_invalid_data_shape(data: np.ndarray) -> None:
    """Reject empty and non-two-dimensional table data."""
    with pytest.raises(ValueError, match='non-empty two-dimensional'):
        Table(data)


def test_normalize_row_label_shapes() -> None:
    """Support scalar, transposed, and multi-column row labels."""
    scalar = Table([[1], [2]], row_labels='row')
    np.testing.assert_array_equal(scalar.data[:, :1], [['row'], ['row']])

    transposed = Table([[1], [2]], row_labels=np.array([['a', 'b']]))
    np.testing.assert_array_equal(transposed.data[:, :1], [['a'], ['b']])

    multi = Table(
        [[1], [2]],
        row_labels=np.array([['a', 'A'], ['b', 'B']]),
    )
    np.testing.assert_array_equal(multi.data[:, :2], [['a', 'A'], ['b', 'B']])
    assert multi.ncol_head == 2
    assert multi.ncol == 3


def test_reject_incompatible_row_labels() -> None:
    """Reject row labels that cannot conform to the data rows."""
    with pytest.raises(ValueError, match='non-conformable'):
        Table([[1], [2]], row_labels=['only one'])


def test_reject_mismatched_headers() -> None:
    """Reject initial and appended headers with the wrong total span."""
    with pytest.raises(ValueError, match='header and data columns'):
        Table([[1, 2]], header=['only one'])

    table = Table([[1, 2]])
    with pytest.raises(ValueError, match='header and data columns'):
        table.append_header(['only one'])


def test_custom_formats_and_alignments() -> None:
    """Apply column-specific formats and alignments."""
    data = np.array([[1.234, 'abcdef']], dtype=object)
    result = str(Table(data, fmt=['.2f', '.3s'], align=['c', 'l']))

    expected = r"""\begin{tabular}{cl}
\toprule
1.23 & abc \\
\bottomrule
\end{tabular}
"""
    assert result == expected


def test_project_scalar_alignment_and_format_around_row_labels() -> None:
    """Project scalar data settings while retaining row-label defaults."""
    table = Table(
        [[1.234, 2.345]],
        row_labels=['row'],
        align='c',
        fmt='.1f',
    )

    expected = r"""\begin{tabular}{lcc}
\toprule
row & 1.2 & 2.3 \\
\bottomrule
\end{tabular}
"""
    assert str(table) == expected


def test_tuple_header_and_data_only_alignment() -> None:
    """Accept tuple headers and prepend default row-label alignment."""
    table = Table(
        [[1, 2]],
        header=('Label', 'A', 'B'),
        row_labels=['row'],
        align=('c', 'r'),
    )

    assert str(table).startswith(
        '\\begin{tabular}{lcr}\n\\toprule\n\\multicolumn{1}{c}{Label} & '
    )


def test_reject_invalid_alignment_and_format_lengths() -> None:
    """Reject column settings that do not match the table width."""
    with pytest.raises(ValueError, match='Alignment length'):
        Table([[1, 2]], align=['l', 'c', 'r'])
    with pytest.raises(ValueError, match='Format length'):
        Table([[1, 2]], fmt=['g', 'g', 'g'])


def test_reject_invalid_default_formats() -> None:
    """Reject invalid default numeric and string formats."""
    with pytest.raises(ValueError, match='float format'):
        Table([[1]], float_fmt='invalid')
    with pytest.raises(ValueError, match='string format'):
        Table([['text']], str_fmt='d')


def test_reject_explicit_output_format() -> None:
    """Reserve renderer injection while alternative formats are unsupported."""
    with pytest.raises(NotImplementedError, match='not implemented'):
        Table([[1]], output_fmt=object())


def test_render_to_stream_and_path(tmp_path: Path) -> None:
    """Render identical output to streams and filesystem paths."""
    table = Table([[1, 2]])
    expected = str(table)

    stream = io.StringIO()
    table.render(stream)
    assert stream.getvalue() == expected

    path = tmp_path / 'table.tex'
    table.render(path)
    assert path.read_text(encoding='utf-8') == expected

    path_from_string = tmp_path / 'table-from-string.tex'
    table.render(str(path_from_string))
    assert path_from_string.read_text(encoding='utf-8') == expected


def test_deprecated_sep_after_uses_row_index_semantics() -> None:
    """Warn and treat scalar sep_after as one zero-based row index."""
    with pytest.warns(DeprecationWarning, match='sep_after.*deprecated'):
        result = str(Table([[0], [1], [2], [3]], sep_after=2))

    expected = r"""\begin{tabular}{r}
\toprule
0 \\
1 \\
2 \\
\midrule
3 \\
\bottomrule
\end{tabular}
"""
    assert result == expected


def test_deprecated_sep_after_sequence_matches_sep() -> None:
    """Interpret a sep_after sequence exactly like sep."""
    data = [[0], [1], [2], [3]]
    with pytest.warns(DeprecationWarning, match='sep_after.*deprecated'):
        deprecated = str(Table(data, sep_after=[0, 2]))

    assert deprecated == str(Table(data, sep=[0, 2]))


def test_separator_precedence() -> None:
    """Prefer sep over sep_every and deprecated sep_after values."""
    data = [[0], [1], [2], [3]]
    with pytest.warns(DeprecationWarning):
        result = str(Table(data, sep=1, sep_every=1, sep_after=0))

    assert result == str(Table(data, sep=1))


def test_periodic_separators() -> None:
    """Insert periodic separators after complete row groups."""
    result = str(Table([[0], [1], [2], [3]], sep_every=2))

    expected = r"""\begin{tabular}{r}
\toprule
0 \\
1 \\
\midrule
2 \\
3 \\
\bottomrule
\end{tabular}
"""
    assert result == expected


@pytest.mark.parametrize(
    ('nan_char', 'expected'),
    [
        ('--', '--'),
        ('NA', 'NA'),
        (None, 'nan'),
    ],
)
def test_render_nan_values(nan_char: str | None, expected: str) -> None:
    """Render NaN values using the configured replacement."""
    result = str(Table([[np.nan]], nan_char=nan_char))

    assert f'\n{expected} \\\\\n' in result


def test_render_negative_numbers() -> None:
    """Preserve the established math-mode negative sign representation."""
    result = str(Table([[-1.5]]))

    assert '$-$1.5' in result


def test_escape_plain_tex_delimiters_and_preserve_raw_markup() -> None:
    """Escape plain delimiters while preserving explicit raw TeX markup."""
    table = Table(
        [['%start', '&start', RawTeX(r'\%done'), RawTeX(r'$\beta$')]],
        header=['%h', '&h', RawTeX(r'\&done'), RawTeX(r'$\gamma$')],
    )

    expected = r"""\begin{tabular}{rrrr}
\toprule
\multicolumn{1}{c}{\%h} & \multicolumn{1}{c}{\&h} & \multicolumn{1}{c}{\&done} & \multicolumn{1}{c}{$\gamma$}\\
\midrule
\%start & \&start & \%done & $\beta$ \\
\bottomrule
\end{tabular}
"""
    assert str(table) == expected


def test_escape_percentage_generated_by_numeric_format() -> None:
    """Escape percentage signs introduced by numeric formatting."""
    result = str(Table([[0.125]], fmt='.1%'))

    assert r'12.5\% \\' in result


def test_render_subheading_and_line_spacing() -> None:
    """Render styled subheadings, rules, escaping, and line spacing."""
    subheading = SubHeading(
        '%Section & more',
        row=1,
        style='BOLD',
        align=Alignment.center,
        rule=True,
        spacing='1ex',
    )
    table = Table(
        [[1, 2], [3, 4]],
        subheadings=subheading,
        linespacing=LineSpacing(0, '0.5ex'),
    )

    expected = r"""\begin{tabular}{rr}
\toprule
1 & 2 \\
\addlinespace[0.5ex] 
\midrule
\multicolumn{2}{c}{\textbf{\%Section \& more}} \\
\addlinespace[1ex] 
3 & 4 \\
\bottomrule
\end{tabular}
"""
    assert str(table) == expected


def test_render_subheading_with_two_sided_spacing_and_custom_rule() -> None:
    """Render two-sided spacing and a custom-width subheading rule."""
    subheading = SubHeading(
        'Section',
        row=0,
        rule=0.4,
        spacing=('1ex', '2ex'),
    )

    result = str(Table([[1, 2]], subheadings=subheading))
    assert (
        '\\addlinespace[1ex] \n'
        '\\midrule[0.4]\n'
        '\\multicolumn{2}{l}{Section} \\\\\n'
        '\\addlinespace[2ex] \n'
    ) in result


def test_false_subheading_rule_is_omitted() -> None:
    """Omit a subheading rule when its value is false."""
    result = str(Table([[1]], subheadings=SubHeading('Section', 0, rule=False)))

    assert '\\midrule' not in result


def test_add_subheadings() -> None:
    """Add individual and iterable subheadings after construction."""
    table = Table([[1], [2]])
    table.add_subheading(SubHeading('First', row=0))
    table.add_subheading([SubHeading('Second', row=1, style='italic')])

    result = str(table)
    assert result.index('First') < result.index('1 \\')
    assert result.index(r'\textit{Second}') < result.index('2 \\')


def test_reject_unsupported_subheading_style() -> None:
    """Reject unsupported subheading styles while rendering."""
    table = Table([[1]], subheadings=SubHeading('Section', 0, style='underline'))

    with pytest.raises(ValueError, match='Unsupported style'):
        str(table)

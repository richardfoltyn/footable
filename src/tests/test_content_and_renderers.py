"""Tests for semantic content, formatting, and renderer boundaries.

Author: Richard Foltyn
"""

import io
from pathlib import Path
import subprocess
import sys
from typing import ClassVar

import numpy as np
import pytest

from footable import RawTeX, SubHeading, Table
from footable._formatting import format_cell
from footable._model import TableModel
from footable.renderers import TeXFormat, tex_escape


class FakeRenderer:
    """
    Provide a small non-TeX renderer for contract tests.

    Attributes
    ----------
    calls
        Number of completed render calls.
    """

    calls: ClassVar[int] = 0

    def render(self, model: TableModel) -> str:
        """
        Render fallback display text from the first body row.

        Parameters
        ----------
        model
            Normalized table model.

        Returns
        -------
        Pipe-delimited display text with a final newline.
        """
        type(self).calls += 1
        values = [
            format_cell(value, column, model.nan_char).text
            for value, column in zip(model.data[0], model.columns, strict=True)
        ]
        return '|'.join(values) + '\n'


class FailingRenderer:
    """Renderer that fails before output handling begins."""

    def render(self, model: TableModel) -> str:
        """
        Raise a representative formatting failure.

        Parameters
        ----------
        model
            Normalized table model used to construct the error message.

        Raises
        ------
        ValueError
            Always raised to simulate renderer failure.
        """
        raise ValueError(f'cannot render {model.nrow} row')


def test_ordinary_tables_do_not_import_pandas() -> None:
    """Keep the optional pandas dependency out of generic construction."""
    command = (
        'import sys; from footable import Table; Table([[1]]); '
        "assert 'pandas' not in sys.modules"
    )

    subprocess.run([sys.executable, '-c', command], check=True)


def test_strict_encoder_escapes_every_tex_special_once() -> None:
    """Encode all standard TeX text-mode special characters in one pass."""
    plain = '#$%&_{}~^\\'
    expected = (
        r'\#\$\%\&\_\{\}\textasciitilde{}'
        r'\textasciicircum{}\textbackslash{}'
    )

    assert tex_escape(plain) == expected
    assert expected in str(Table([[plain]]))


def test_raw_tex_from_plain_text_escapes_without_interpolation() -> None:
    """Freeze fully encoded plain text and retain its original fallback."""
    plain = r'{name}: #$%&_~^\\'
    value = RawTeX.from_plain_text(plain)

    assert value.text == tex_escape(plain)
    assert value.fallback == plain
    assert r'\{name\}' in value.text
    assert value.text in str(Table([[value]]))


def test_raw_tex_from_template_escapes_formatted_values() -> None:
    """Preserve trusted template markup while encoding formatted substitutions."""
    value = RawTeX.from_template(
        r'\textbf{{{label}}}: {share:.1%}',
        label='S&P_1',
        share=0.125,
        fallback='S&P_1: 12.5%',
    )

    assert value.text == r'\textbf{S\&P\_1}: 12.5\%'
    assert value.fallback == 'S&P_1: 12.5%'
    assert value.text in str(Table([[value]]))


def test_raw_tex_from_template_rejects_nested_raw_tex() -> None:
    """Require dynamic trusted TeX to remain explicit at the outer call site."""
    with pytest.raises(TypeError, match='cannot be interpolated'):
        RawTeX.from_template('{value}', value=RawTeX(r'$x$'))


def test_strict_content_boundary_covers_table_text_locations() -> None:
    """Apply strict encoding to headers, row labels, subheadings, and missing text."""
    table = Table(
        [[np.nan]],
        header=['H#'],
        row_labels=['R&'],
        subheadings=SubHeading('S_', row=0),
        nan_char='N%',
    )

    result = str(table)
    assert r'H\#' in result
    assert r'R\&' in result
    assert r'S\_' in result
    assert r'N\%' in result


def test_formatting_precedes_strict_encoding() -> None:
    """Format strings and numbers before passing their display text to TeX."""
    table = Table([['%abc', 0.125]], fmt=['.3s', '.1%'])

    assert r'\%ab & 12.5\%' in str(table)


def test_raw_tex_bypasses_formatting_and_encoding() -> None:
    """Emit trusted TeX exactly in body, header, labels, and subheadings."""
    fragments = [
        RawTeX(r'$R^2$', fallback='R squared'),
        RawTeX(r'$\beta_{\Type}$', fallback='beta'),
        RawTeX(r'\scriptsize{[$1.0$, $2.0$]}'),
        RawTeX(r'$\checkmark$', fallback='yes'),
        RawTeX(r'\$4,030', fallback='$4,030'),
        RawTeX(r'$-$0.2\%', fallback='-0.2%'),
    ]
    table = Table(
        [fragments],
        header=[RawTeX(r'\textbf{Header}')] * len(fragments),
        row_labels=[RawTeX(r'\hspace{1em}(a)')],
        fmt='.1f',
        subheadings=SubHeading(RawTeX(r'$\gamma$'), row=0),
    )

    result = str(table)
    for fragment in fragments:
        assert fragment.text in result
    assert r'\textbf{Header}' in result
    assert r'\hspace{1em}(a)' in result
    assert r'$\gamma$' in result
    assert r'\textbackslash{}' not in result


def test_non_tex_renderer_uses_raw_fallback() -> None:
    """Pass one normalized model to a non-TeX renderer and expose fallbacks."""
    renderer = FakeRenderer()
    table = Table(
        [
            [
                RawTeX(r'$R^2$', fallback='R squared'),
                RawTeX(r'\alpha'),
                'S&P 500',
            ]
        ],
        output_fmt=renderer,
    )

    assert str(table) == 'R squared|\\alpha|S&P 500\n'
    assert FakeRenderer.calls > 0


def test_explicit_tex_renderer_and_legacy_mode() -> None:
    """Inject TeX renderers and retain an opt-in legacy content mode."""
    strict = str(Table([[r'$x$']], output_fmt=TeXFormat()))
    legacy = str(Table([[r'$x$ & 20%']], output_fmt=TeXFormat(text_mode='legacy')))

    assert r'\$x\$' in strict
    assert r'$x$ \& 20\%' in legacy
    assert r'\textbackslash{}' not in legacy


def test_legacy_encoder_counts_preceding_backslashes() -> None:
    """Distinguish escaped delimiters from delimiters after paired slashes."""
    result = str(
        Table(
            [[r'\% one \\% two \& three \\& four']],
            output_fmt=TeXFormat(text_mode='legacy'),
        )
    )

    assert r'\% one \\\% two \& three \\\& four' in result


def test_renderer_failure_does_not_truncate_path(tmp_path: Path) -> None:
    """
    Render complete text before opening or replacing an output path.

    Parameters
    ----------
    tmp_path
        Temporary output directory supplied by pytest.
    """
    path = tmp_path / 'table.tex'
    path.write_text('keep me', encoding='utf-8')
    table = Table([[1]], output_fmt=FailingRenderer())

    with pytest.raises(ValueError, match='cannot render'):
        table.render(path)
    assert path.read_text(encoding='utf-8') == 'keep me'


def test_render_to_stream_writes_renderer_result_once() -> None:
    """Use the same complete renderer result for stream output."""
    stream = io.StringIO()
    Table([[1]], output_fmt=FakeRenderer()).render(stream)

    assert stream.getvalue() == '1\n'


def test_numeric_scalar_robustness() -> None:
    """Format large and NumPy scalars without whole-column float coercion."""
    huge = 10**400
    table = Table(
        [[huge, -huge, np.int64(-2), np.float64(-2.5), -0.0, complex(1, 2)]],
    )

    result = str(table)
    assert str(huge) in result
    assert f'$-${huge}' in result
    assert '$-$2' in result
    assert '$-$2.5' in result
    assert ' & 0 & ' in result
    assert '(1+2j)' in result


def test_infinities_and_heterogeneous_columns() -> None:
    """Handle infinities and infer heterogeneous columns from all values."""
    result = str(Table([[np.inf, -np.inf, 1], [2.0, 3.0, 'text']]))

    assert 'inf & $-$inf & 1' in result
    assert '2 & 3 & text' in result


@pytest.mark.parametrize('sep_every', [0, -1, 1.5, True])
def test_reject_nonpositive_or_noninteger_sep_every(sep_every: object) -> None:
    """
    Require periodic separator sizes to be positive integers.

    Parameters
    ----------
    sep_every
        Invalid separator interval under test.
    """
    with pytest.raises(ValueError, match='positive integer'):
        Table([[1]], sep_every=sep_every)  # type: ignore


def test_two_sided_subheading_rules() -> None:
    """Normalize independently controlled rules above and below subheadings."""
    table = Table(
        [[1]],
        subheadings=SubHeading('Section', row=0, rule=(True, False)),
    )

    result = str(table)
    assert result.count(r'\midrule') == 1
    assert result.index(r'\midrule') < result.index('Section')


def test_regular_tex_renderer_emits_coherent_rules() -> None:
    """Use hline and cline rules when booktabs is disabled."""
    result = str(
        Table(
            [[1, 2], [3, 4]],
            header=['A', 'B'],
            sep=0,
            output_fmt=TeXFormat(booktabs=False),
        )
    )

    assert result.count(r'\hline') == 4
    assert r'\toprule' not in result

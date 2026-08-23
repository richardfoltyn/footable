"""Renderer contract and TeX table renderer.

Author: Richard Foltyn
"""

from collections.abc import Callable
from typing import ClassVar, Literal, Protocol, runtime_checkable

from ._formatting import format_cell
from ._model import NormalizedSubHeading, TableModel
from .components import HeadCell
from .content import RawTeX, _escape_tex_text
from .enums import Alignment


@runtime_checkable
class OutputFormat(Protocol):
    """Structural renderer contract used by :class:`footable.Table`."""

    def render(self, model: TableModel) -> str:
        """
        Return a complete rendering of a normalized table model.

        Parameters
        ----------
        model
            Normalized table model.

        Returns
        -------
        Complete rendered table text.
        """
        ...


def tex_escape(text: str) -> str:
    """
    Encode plain text for TeX using strict one-pass escaping.

    Parameters
    ----------
    text
        Plain input text.

    Returns
    -------
    TeX-safe text.
    """
    return _escape_tex_text(text)


def _legacy_tex_escape(text: str) -> str:
    """
    Escape unescaped percent and ampersand characters in legacy content.

    Parameters
    ----------
    text
        Content that may contain intentional TeX markup.

    Returns
    -------
    Legacy content with unescaped ``%`` and ``&`` protected.
    """
    result: list[str] = []
    for i, char in enumerate(text):
        if char in {'%', '&'}:
            slash_count = 0
            j = i - 1
            while j >= 0 and text[j] == '\\':
                slash_count += 1
                j -= 1
            if slash_count % 2 == 0:
                result.append('\\')
        result.append(char)
    return ''.join(result)


class TeXFormat:
    """TeX renderer for regular and booktabs tables."""

    mappings: ClassVar[dict[Alignment, str]] = {
        Alignment.left: 'l',
        Alignment.center: 'c',
        Alignment.right: 'r',
    }

    def __init__(
        self,
        booktabs: bool = True,
        cmidrule_trim: bool = True,
        text_mode: Literal['strict', 'legacy'] = 'strict',
    ) -> None:
        """
        Initialize the TeX renderer.

        Parameters
        ----------
        booktabs
            If ``True``, emit booktabs-style rules.
        cmidrule_trim
            If ``True``, trim the ends of booktabs partial rules.
        text_mode
            Plain-string handling mode. Strict mode escapes all TeX specials;
            legacy mode preserves markup and escapes only unescaped ``%`` and ``&``.

        Raises
        ------
        ValueError
            If the text mode is unsupported.
        """
        if text_mode == 'strict':
            self._encode: Callable[[str], str] = tex_escape
        elif text_mode == 'legacy':
            self._encode = _legacy_tex_escape
        else:
            raise ValueError(f'Unsupported TeX text mode: {text_mode}')
        self.booktabs = booktabs
        self.cmidrule_trim = cmidrule_trim
        self.text_mode = text_mode

    def render(self, model: TableModel) -> str:
        """
        Render a normalized model as one complete TeX string.

        Parameters
        ----------
        model
            Normalized table model.

        Returns
        -------
        Complete TeX table, including its final newline.
        """
        lines = self._render_preamble(model)
        lines.extend(self._render_headers(model))
        lines.extend(self._render_body(model))
        lines.extend(self._render_epilogue())
        return '\n'.join(lines) + '\n'

    def _render_preamble(self, model: TableModel) -> list[str]:
        """
        Render the tabular declaration and top rule.

        Parameters
        ----------
        model
            Normalized table model.

        Returns
        -------
        Preamble output lines.
        """
        align = ''.join(self.mappings[column.align] for column in model.columns)
        lines = [rf'\begin{{tabular}}{{{align}}}']
        lines.append(r'\toprule' if self.booktabs else r'\hline')
        return lines

    def _render_headers(self, model: TableModel) -> list[str]:
        """
        Render all header rows and their partial rules.

        Parameters
        ----------
        model
            Normalized table model.

        Returns
        -------
        Header output lines.
        """
        lines: list[str] = []
        for row in model.headers:
            offset = 1
            cells: list[str] = []
            rules: list[str] = []
            for cell in row:
                cells.append(self._render_header_cell(cell))
                if cell.sep and not cell.placeholder:
                    stop = offset + cell.span - 1
                    if self.booktabs:
                        trim = '(lr)' if self.cmidrule_trim else ''
                        rules.append(rf'\cmidrule{trim}{{{offset}-{stop}}}')
                    else:
                        rules.append(rf'\cline{{{offset}-{stop}}}')
                offset += cell.span
            lines.append(' & '.join(cells) + r'\\')
            if rules:
                lines.append(' '.join(rules))

        if model.headers:
            lines.append(r'\midrule' if self.booktabs else r'\hline')
        return lines

    def _render_header_cell(self, cell: HeadCell) -> str:
        """
        Render one header cell and its span.

        Parameters
        ----------
        cell
            Normalized header cell.

        Returns
        -------
        TeX multicolumn fragment.
        """
        text = self._encode_content(cell.text)
        align = self.mappings[cell.align]
        return rf'\multicolumn{{{cell.span}}}{{{align}}}{{{text}}}'

    def _render_body(self, model: TableModel) -> list[str]:
        """
        Render subheadings, body rows, separators, and spacing.

        Parameters
        ----------
        model
            Normalized table model.

        Returns
        -------
        Body output lines.

        Raises
        ------
        TypeError
            If a column format cannot be applied to a value type.
        ValueError
            If a format specification or subheading style is unsupported.
        """
        lines: list[str] = []
        for i, row in enumerate(model.data):
            for subheading in model.subheadings_by_row.get(i, []):
                lines.extend(self._render_subheading(subheading, model.ncol))

            cells: list[str] = []
            for value, column in zip(row, model.columns, strict=True):
                formatted = format_cell(value, column, model.nan_char)
                text = (
                    formatted.tex_override
                    if formatted.tex_override is not None
                    else self._encode(formatted.text)
                )
                if formatted.negative:
                    text = '$-$' + text
                cells.append(text)
            lines.append(' & '.join(cells) + r' \\')

            if i in model.separators and i != model.nrow - 1:
                lines.append(r'\midrule' if self.booktabs else r'\hline')
            for spacing in model.linespacing_by_row.get(i, []):
                lines.append(rf'\addlinespace[{spacing.height}] ')
        return lines

    def _render_subheading(
        self,
        subheading: NormalizedSubHeading,
        ncol: int,
    ) -> list[str]:
        """
        Render one normalized subheading.

        Parameters
        ----------
        subheading
            Normalized semantic subheading.
        ncol
            Number of columns spanned by the subheading.

        Returns
        -------
        Subheading, rule, and spacing output lines.

        Raises
        ------
        ValueError
            If the requested font style is unsupported.
        """
        lines: list[str] = []
        if subheading.spacing_above is not None:
            lines.append(rf'\addlinespace[{subheading.spacing_above}] ')
        self._append_rule(lines, subheading.rule_above)

        text = self._encode_content(subheading.content)
        text = _apply_style(text, subheading.style)
        if ncol > 1:
            align = self.mappings[subheading.align]
            text = rf'\multicolumn{{{ncol}}}{{{align}}}{{{text}}}'
        lines.append(text + r' \\')

        self._append_rule(lines, subheading.rule_below)
        if subheading.spacing_below is not None:
            lines.append(rf'\addlinespace[{subheading.spacing_below}] ')
        return lines

    def _append_rule(
        self,
        lines: list[str],
        spec: bool | float | str | None,
    ) -> None:
        """
        Append a full-width rule when requested.

        Parameters
        ----------
        lines
            Output line collection to update.
        spec
            Rule flag or width specification.
        """
        if not spec:
            return
        if not self.booktabs:
            lines.append(r'\hline')
        elif isinstance(spec, bool):
            lines.append(r'\midrule')
        else:
            lines.append(rf'\midrule[{spec}]')

    def _render_epilogue(self) -> list[str]:
        """
        Render the bottom rule and tabular terminator.

        Returns
        -------
        Epilogue output lines.
        """
        rule = r'\bottomrule' if self.booktabs else r'\hline'
        return [rule, r'\end{tabular}']

    def _encode_content(self, content: object) -> str:
        """
        Encode plain semantic content while preserving trusted TeX.

        Parameters
        ----------
        content
            Plain content or a trusted TeX value.

        Returns
        -------
        TeX-safe or explicitly trusted content.
        """
        if isinstance(content, RawTeX):
            return content.text
        return self._encode(str(content))


def _apply_style(text: str, style: str | None = None) -> str:
    """
    Wrap encoded content in a supported TeX font style.

    Parameters
    ----------
    text
        Encoded or trusted TeX content.
    style
        Optional ``bold`` or ``italic`` style name.

    Returns
    -------
    Content wrapped in the requested TeX style.

    Raises
    ------
    ValueError
        If ``style`` is unsupported.
    """
    if not style:
        return text
    if style.lower() == 'italic':
        return rf'\textit{{{text}}}'
    if style.lower() == 'bold':
        return rf'\textbf{{{text}}}'
    raise ValueError(f'Unsupported style {style.lower()}')

"""
Renderer implementations for outputting tables in various formats.

This work is licensed under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/

Author: Richard Foltyn
"""

from __future__ import annotations

from collections.abc import Iterable
import re
from typing import Any, ClassVar, TextIO

import numpy as np

from .components import Column, HeadCell, HeadRow, LineSpacing, SubHeading
from .enums import Alignment
from .helpers import anything_to_tuple

TEX_ESCAPE_MAP = {
    r'%': r'\%',
    r'&': r'\&',
}

TEX_PATTERN = r'(?<=[^\\])(%|\&)'
TEX_REGEX = re.compile(TEX_PATTERN)


def tex_escape(text: str) -> str:
    """
    Escape TeX special characters in given text.

    Parameters
    ----------
    text
        The input text to escape.

    Returns
    -------
    The escaped text.
    """
    s = TEX_REGEX.sub(lambda match: TEX_ESCAPE_MAP[match.group()], text)
    return s


class OutputFormat:
    """Base class for all table output renderers."""

    def render(
        self,
        data: np.ndarray,
        headers: list[HeadRow],
        columns: list[Column],
        file: TextIO,
        **kwargs: Any,
    ) -> None:
        """
        Render a table to a file-like object.

        Parameters
        ----------
        data
            The 2D array of data to render.
        headers
            The list of header rows.
        columns
            The column alignment and formatting specifications.
        file
            The file-like object to write to.
        **kwargs
            Additional arguments.
        """
        pass


class TeXFormat(OutputFormat):
    """LaTeX renderer for tables, supporting regular and booktabs tables."""

    mappings: ClassVar[dict[Alignment, str]] = {
        Alignment.left: 'l',
        Alignment.center: 'c',
        Alignment.right: 'r',
    }

    def __init__(self, booktabs: bool = True, cmidrule_trim: bool = True) -> None:
        """
        Initialize the TeX renderer.

        Parameters
        ----------
        booktabs
            If True, use booktabs style rules.
        cmidrule_trim
            If True, trim midrules at the ends.
        """
        self.booktabs = booktabs
        self.cmidrule_trim = cmidrule_trim

    def render(
        self,
        data: np.ndarray,
        headers: list[HeadRow],
        columns: list[Column],
        file: TextIO,
        **kwargs: Any,
    ) -> None:
        """
        Render the LaTeX table.

        Parameters
        ----------
        data
            The 2D array of data to render.
        headers
            The list of header rows.
        columns
            The column alignment and formatting specifications.
        file
            The file-like object to write to.
        **kwargs
            Additional arguments.
        """
        self.render_preamble(columns, file)
        self.render_header(headers, file)
        self.render_data(data, columns, file, **kwargs)
        self.render_epilogue(file)

    def render_preamble(self, columns: list[Column], file: TextIO) -> None:
        """
        Render the LaTeX table preamble.

        Parameters
        ----------
        columns
            The column specifications.
        file
            The file-like object to write to.
        """
        align_str = [self.mappings[c.align] for c in columns]
        print(r'\begin{tabular}{' + ''.join(align_str) + r'}', file=file)
        if self.booktabs:
            print(r'\toprule', file=file)

    def render_epilogue(self, file: TextIO) -> None:
        """
        Render the LaTeX table epilogue.

        Parameters
        ----------
        file
            The file-like object to write to.
        """
        if self.booktabs:
            print(r'\bottomrule', file=file)

        print(r'\end{tabular}', file=file)

    def render_header(self, headers: list[HeadRow], file: TextIO) -> None:
        """
        Render the LaTeX table header.

        Parameters
        ----------
        headers
            The list of header rows.
        file
            The file-like object to write to.
        """
        for _i, hrow in enumerate(headers):
            offset = 1
            cell_str = []
            rules_str = []
            for _j, hcell in enumerate(hrow):
                cell_str.append(self.render_hcell(hcell))
                if hcell.sep and self.booktabs and not hcell.placeholder:
                    tr = ''
                    if self.cmidrule_trim:
                        tr = '(lr)'
                    s = f'\\cmidrule{tr}{{{offset}-{offset + hcell.span - 1}}}'
                    rules_str.append(s)
                offset += hcell.span

            print(' & '.join(cell_str) + r'\\', file=file)
            if len(rules_str) > 0:
                print(' '.join(rules_str), file=file)

        if self.booktabs and len(headers) > 0:
            print(r'\midrule', file=file)

    def render_data(
        self,
        data: np.ndarray,
        columns: list[Column],
        file: TextIO,
        sep: tuple[int, ...] | list[int] | np.ndarray | None = None,
        nan_char: str | None = None,
        subheadings: Iterable[SubHeading] | SubHeading | None = None,
        linespacing: Iterable[LineSpacing] | LineSpacing | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Render data block of LaTeX table.

        Parameters
        ----------
        data
            The 2D data array.
        columns
            The column alignment and formatting specifications.
        file
            The file-like object to write to.
        sep
            Indices of rows after which a horizontal separator should be printed.
        nan_char
            String used in place of NaN values.
        subheadings
            Subheadings to be rendered before specific rows.
        linespacing
            Spacing heights to be added after specific rows.
        **kwargs
            Additional arguments.
        """
        # columns include any row labels!
        nrow, ncol = data.shape

        subheadings_t = anything_to_tuple(subheadings, force=True)
        linespacing_t = anything_to_tuple(linespacing, force=True)

        # Use empty list of horizontal separators by default
        if sep is None:
            sep = ()

        fmt_list = [f'{{arr[{i:d}]:{o.fmt:s}}}' for i, o in enumerate(columns)]

        # Identify numeric columns and insert a formatting field for
        # possible minus signs. We want minus signs to be printed as $-$.
        isnum = np.array([c.isnumeric for c in columns], dtype=bool)
        has_num = any(isnum)
        inum = 0
        for i, c in enumerate(columns):
            if c.isnumeric:
                fmt_list[i] = f'{{sgn[{inum:d}]:s}}{fmt_list[i]:s}'
                inum += 1

        fmt_list_arr = np.array(fmt_list)

        inum_indices = np.where(isnum)[0]

        for i in range(nrow):
            # --- Process any subheading for this row ---

            shs = [sh for sh in subheadings_t if sh.row == i]
            for sh in shs:
                spacing = anything_to_tuple(sh.spacing, force=True)
                rules = anything_to_tuple(sh.rule, force=True)
                if len(spacing) > 1:
                    print(rf'\addlinespace[{spacing[0]}] ', file=file)

                # Rule above subheader
                if len(rules) > 0:
                    self._render_mid_rule(rules[0], file)

                txt = _apply_style(sh.text, sh.style)
                if ncol > 1:
                    txt = (
                        rf'\multicolumn{{{ncol}}}{{{self.mappings[sh.align]}}}{{{txt}}}'
                    )
                txt += r' \\'
                print(txt, file=file)

                # Print rule below the subheading
                if len(rules) > 1:
                    self._render_mid_rule(rules[1], file)

                if spacing:
                    print(rf'\addlinespace[{spacing[-1]}] ', file=file)

            x = data[i]

            # TeX: escape all string data
            x = np.array(
                [tex_escape(v) if isinstance(v, str) else v for v in x],
                dtype=object,
            )

            # Isolate floating-point-type columns, otherwise we cannot call
            # isnan() on an array with dtype=object
            xx = np.array(x[inum_indices], dtype=np.float64)
            # Check if any NaNs are present and if they should be replaced.
            fix_nan = nan_char is not None and np.any(np.isnan(xx))

            fmt_list_i = np.copy(fmt_list_arr)

            if fix_nan:
                inan_fix = inum_indices[np.isnan(xx)]
                # Overwrite formatting for array elements with NaNs
                fmt_list_i[inan_fix] = nan_char
            else:
                fmt_list_i = fmt_list_arr

            fmt_str = ' & '.join(fmt_list_i) + r' \\'

            if has_num:
                # Check which elements are numeric and negative, and insert
                # $-$ in that case.
                neg = x[inum_indices] < 0
                sgn = ['$-$' if x else '' for x in neg]
                # Apply abs. value to all numerical values since sign is
                # taken care of separately.
                x[inum_indices] = np.abs(x[inum_indices])
                txt = fmt_str.format(arr=x, sgn=sgn)
            else:
                txt = fmt_str.format(arr=x)

            # Do quick and dirty LaTeX replacement of %, including only those that
            # are not preceded by \
            txt = re.sub(r'(?<=[^\\])(?P<char>%)', r'\\\g<char>', txt)
            print(txt, file=file)

            # Do not print separator after last row as we'll add a bottom rule
            # there.
            do_sep = (i in sep) and i != (nrow - 1)

            if self.booktabs and do_sep:
                print(r'\midrule', file=file)

            # --- Process line spacing for this row ---

            lspacing = [lsp for lsp in linespacing_t if lsp.row == i]
            for lsp in lspacing:
                print(rf'\addlinespace[{lsp.height}] ', file=file)

    def render_hcell(self, hcell: HeadCell) -> str:
        """
        Render a header cell in LaTeX.

        Parameters
        ----------
        hcell
            The header cell instance to render.

        Returns
        -------
        The LaTeX representation of the header cell.
        """
        text = tex_escape(hcell.text)
        s = rf'\multicolumn{{{hcell.span}}}{{{self.mappings[hcell.align]}}}{{{text}}}'
        return s

    @staticmethod
    def _render_mid_rule(spec: bool | int | float | str | None, file: TextIO) -> None:
        """
        Render mid rule in LaTeX table.

        Parameters
        ----------
        spec
            Width or flag for the midrule.
        file
            File handle to write to.
        """
        if spec:
            if isinstance(spec, bool):
                # midrule with default width
                print(r'\midrule', file=file)
            else:
                # midrule with user-specified width
                print(rf'\midrule[{spec}]', file=file)


def _apply_style(text: str, style: str | None = None) -> str:
    """
    Apply a font style like bold or italic in LaTeX formatting.

    Parameters
    ----------
    text
        The input text.
    style
        The style name ('bold' or 'italic').

    Returns
    -------
    The formatted text.

    Raises
    ------
    ValueError
        If an unsupported style is requested.
    """
    if not style:
        return text

    style = style.lower()

    if style == 'italic':
        s = rf'\textit{{{text}}}'
    elif style == 'bold':
        s = rf'\textbf{{{text}}}'
    else:
        raise ValueError(f'Unsupported style {style}')

    return s

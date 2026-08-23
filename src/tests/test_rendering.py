"""
Tests for table rendering and formatting features.

Author: Richard Foltyn
"""

import numpy as np

import footable as ft
from footable import Alignment, HeadCell


def test_render_numeric_table() -> None:
    """Render a numeric array as a basic table."""
    data = np.arange(12).reshape((4, -1))

    result = str(ft.Table(data))

    expected = r"""\begin{tabular}{rrr}
\toprule
0 & 1 & 2 \\
3 & 4 & 5 \\
6 & 7 & 8 \\
9 & 10 & 11 \\
\bottomrule
\end{tabular}
"""
    assert result == expected


def test_detect_column_formats() -> None:
    """Detect string, integer, and floating-point column formats."""
    data = np.array([['row 1', 1, 1.5], ['row 2', 2.1, 2.0]], dtype=object)

    result = str(ft.Table(data))

    expected = r"""\begin{tabular}{rrr}
\toprule
row 1 & 1 & 1.5 \\
row 2 & 2.1 & 2 \\
\bottomrule
\end{tabular}
"""
    assert result == expected


def test_render_row_labels() -> None:
    """Render row labels before the data columns."""
    data = np.arange(10).reshape((2, 5))

    result = str(ft.Table(data, row_labels=['lbl1', 'lbl2']))

    expected = r"""\begin{tabular}{lrrrrr}
\toprule
lbl1 & 0 & 1 & 2 & 3 & 4 \\
lbl2 & 5 & 6 & 7 & 8 & 9 \\
\bottomrule
\end{tabular}
"""
    assert result == expected


def test_render_header_with_implicit_row_label_cell() -> None:
    """Render an empty header cell when row-label headers are omitted."""
    data = np.arange(10).reshape((2, 5))
    table = ft.Table(
        data,
        row_labels=['R1', 'R2'],
        header=['C1', 'C2', 'C3', 'C4', 'C5'],
    )

    result = str(table)

    expected = r"""\begin{tabular}{lrrrrr}
\toprule
\multicolumn{1}{c}{} & \multicolumn{1}{c}{C1} & \multicolumn{1}{c}{C2} & \multicolumn{1}{c}{C3} & \multicolumn{1}{c}{C4} & \multicolumn{1}{c}{C5}\\
\midrule
R1 & 0 & 1 & 2 & 3 & 4 \\
R2 & 5 & 6 & 7 & 8 & 9 \\
\bottomrule
\end{tabular}
"""
    assert result == expected


def test_render_multicolumn_headers() -> None:
    """Render explicit row-label and multicolumn headers."""
    data = np.arange(10).reshape((2, 5))
    table = ft.Table(
        data,
        row_labels=['R1', 'R2'],
        header=['Row label', 'C1', 'C2', 'C3', 'C4', 'C5'],
    )
    table.append_header(
        [
            HeadCell('C123', span=3, align=Alignment.center),
            HeadCell('C45', span=2),
        ]
    )

    result = str(table)

    expected = r"""\begin{tabular}{lrrrrr}
\toprule
\multicolumn{1}{c}{Row label} & \multicolumn{1}{c}{C1} & \multicolumn{1}{c}{C2} & \multicolumn{1}{c}{C3} & \multicolumn{1}{c}{C4} & \multicolumn{1}{c}{C5}\\
\multicolumn{1}{c}{} & \multicolumn{3}{c}{C123} & \multicolumn{2}{c}{C45}\\
\cmidrule(lr){2-4} \cmidrule(lr){5-6}
\midrule
R1 & 0 & 1 & 2 & 3 & 4 \\
R2 & 5 & 6 & 7 & 8 & 9 \\
\bottomrule
\end{tabular}
"""
    assert result == expected

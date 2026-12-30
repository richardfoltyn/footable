"""Demonstrate headers, row labels, subheadings, spacing, and separators.

Author: Richard Foltyn
"""

from footable import HeadCell, LineSpacing, RawTeX, SubHeading, Table


def main() -> None:  # noqa: D103
    section = RawTeX.from_template(
        r'\hspace{{1em}} {label}',
        label='Panel A: S&P sample',
        fallback='Panel A: S&P sample',
    )
    table = Table(
        [[1200, 0.25], [900, 0.1875], [1500, 0.3125]],
        row_labels=['All', 'Group 1', 'Group 2'],
        header=[HeadCell('Outcomes', span=2)],
        fmt=[',.0f', '.1%'],
        subheadings=SubHeading(
            section,
            row=0,
            style='bold',
            rule=(True, False),
            spacing=('0.3ex', '0.3ex'),
        ),
        linespacing=LineSpacing(row=1, height='0.5ex'),
        sep=1,
    )
    table.append_header(['Count', 'Share'])
    print(table, end='')


if __name__ == '__main__':
    main()

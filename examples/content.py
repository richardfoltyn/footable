"""Demonstrate plain text, trusted TeX, and RawTeX factories.

Author: Richard Foltyn
"""

from footable import RawTeX, Table


def main() -> None:  # noqa: D103
    label = 'S&P 500_1'
    data = [
        ['Ordinary text', label],
        ['Trusted TeX', RawTeX(r'$R^2$', fallback='R squared')],
        ['Frozen plain text', RawTeX.from_plain_text(label)],
        [
            'Trusted template',
            RawTeX.from_template(
                r'\textbf{{{label}}}: {share:.1%}',
                label=label,
                share=0.125,
                fallback=f'{label}: 12.5%',
            ),
        ],
    ]
    table = Table(data, header=['Content mode', 'Value'], align='l')
    print(table, end='')


if __name__ == '__main__':
    main()

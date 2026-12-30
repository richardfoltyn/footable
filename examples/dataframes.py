"""Demonstrate automatic pandas DataFrame and MultiIndex adaptation.

Requires the optional ``pandas`` dependency.

Author: Richard Foltyn
"""

import pandas as pd

from footable import Table


def main() -> None:  # noqa: D103
    index = pd.MultiIndex.from_tuples(
        [('Control', 'All'), ('Treatment', 'Group 1'), ('Treatment', 'Group 2')],
        names=['Sample', 'Group'],
    )
    columns = pd.MultiIndex.from_tuples(
        [('Estimate', 'Mean'), ('Estimate', 'Std. error'), ('Sample', 'N')]
    )
    df_results = pd.DataFrame(
        [[0.25, 0.03, 1200], [0.31, 0.04, 450], [0.28, pd.NA, 450]],
        index=index,
        columns=columns,
    )

    print(Table(df_results, fmt=['.2f', '.2f', ',g']), end='')


if __name__ == '__main__':
    main()

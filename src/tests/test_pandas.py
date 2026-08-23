"""Tests for lazy pandas DataFrame input adaptation.

Author: Richard Foltyn
"""

import numpy as np
import pandas as pd

from footable import RawTeX, Table


def test_simple_dataframe_infers_header_and_suppresses_default_index() -> None:
    """Infer simple columns and suppress only an unnamed default RangeIndex."""
    df_data = pd.DataFrame({'A': [1, 2], 'B': ['x', 'y']})

    table = Table(df_data)
    result = str(table)

    assert table.ncol_head == 0
    assert table.ncol_data == 2
    assert r'\multicolumn{1}{c}{A}' in result
    assert r'\multicolumn{1}{c}{B}' in result
    assert r'1 & x \\' in result
    assert r'2 & y \\' in result


def test_series_retains_generic_one_row_semantics() -> None:
    """Treat a pandas Series like other one-dimensional array inputs."""
    series = pd.Series([1, 2], index=['ignored', 'metadata'])

    table = Table(series)

    assert table.data.shape == (1, 2)
    assert table.row_head is None
    assert r'1 & 2 \\' in str(table)


def test_meaningful_simple_indexes_become_row_labels() -> None:
    """Retain named, nondefault, and named default-looking indexes."""
    df_named = pd.DataFrame({'A': [1, 2]}, index=pd.Index(['x', 'y'], name='id'))
    df_unnamed = pd.DataFrame({'A': [1, 2]}, index=[2, 4])
    df_range = pd.DataFrame(
        {'A': [1, 2]},
        index=pd.RangeIndex(0, 2, name='observation'),
    )

    named = Table(df_named)
    unnamed = Table(df_unnamed)
    named_range = Table(df_range)

    assert named.ncol_head == 1
    assert r'\multicolumn{1}{c}{id}' in str(named)
    assert r'2 & 1 \\' in str(unnamed)
    assert r'4 & 2 \\' in str(unnamed)
    assert r'\multicolumn{1}{c}{observation}' in str(named_range)


def test_row_multiindex_creates_one_label_column_per_level() -> None:
    """Preserve every row MultiIndex value and render level names."""
    index = pd.MultiIndex.from_tuples(
        [('A', 1), ('A', 2), ('B', 1)],
        names=['group', None],
    )
    df_data = pd.DataFrame({'value': [10, 20, 30]}, index=index)

    table = Table(df_data)
    result = str(table)

    assert table.ncol_head == 2
    np.testing.assert_array_equal(
        table.row_head,
        np.array([['A', 1], ['A', 2], ['B', 1]], dtype=object),
    )
    assert r'\multicolumn{1}{c}{group}' in result
    assert r'\multicolumn{1}{c}{}' in result
    assert r'A & 1 & 10 \\' in result
    assert r'A & 2 & 20 \\' in result
    assert r'B & 1 & 30 \\' in result


def test_column_multiindex_uses_adjacent_prefix_spans() -> None:
    """Merge only adjacent column labels with an identical level prefix."""
    columns = pd.MultiIndex.from_tuples(
        [('A', 'x'), ('A', 'x'), ('B', 'x'), ('A', 'x')]
    )
    df_data = pd.DataFrame([[1, 2, 3, 4]], columns=columns)

    result = str(Table(df_data))

    assert result.count(r'\multicolumn{2}{c}{A}') == 1
    assert result.count(r'\multicolumn{1}{c}{A}') == 1
    assert result.count(r'\multicolumn{1}{c}{B}') == 1
    assert result.count(r'\multicolumn{2}{c}{x}') == 1
    assert r'\cmidrule(lr){1-2}' in result
    assert r'\cmidrule(lr){3-3}' not in result


def test_explicit_dataframe_metadata_overrides_are_independent() -> None:
    """Replace inferred headers and row labels independently."""
    df_data = pd.DataFrame(
        {'inferred': [1, 2]},
        index=pd.Index(['a', 'b'], name='original'),
    )

    header_override = str(Table(df_data, header=['Index', 'Explicit']))
    labels_override = str(Table(df_data, row_labels=['x', 'y']))

    assert 'inferred' not in header_override
    assert 'Explicit' in header_override
    assert 'original' not in labels_override
    assert r'x & 1 \\' in labels_override
    assert r'y & 2 \\' in labels_override


def test_mixed_dataframe_dtypes_and_missing_values() -> None:
    """Use dtype hints and pandas missing semantics without renderer imports."""
    df_data = pd.DataFrame(
        {
            'integer': pd.Series([1, pd.NA], dtype='Int64'),
            'float': pd.Series([1.5, np.nan], dtype='Float64'),
            'boolean': pd.Series([True, pd.NA], dtype='boolean'),
            'string': pd.Series(['x', pd.NA], dtype='string'),
            'category': pd.Series(['a', 'b'], dtype='category'),
            'datetime': pd.to_datetime(['2024-01-01', None]),
        }
    )

    result = str(Table(df_data))

    assert '1 & 1.5 & True & x & a & 2024-01-01 00:00:00' in result
    assert '-- & -- & -- & -- & b & --' in result


def test_dataframe_preserves_duplicate_labels_and_order() -> None:
    """Keep duplicate columns and their original order."""
    df_data = pd.DataFrame([[1, 2, 3]], columns=['B', 'A', 'B'])

    result = str(Table(df_data))

    assert result.index('{B}') < result.index('{A}') < result.rindex('{B}')
    assert r'1 & 2 & 3 \\' in result


def test_dataframe_preserves_raw_tex_in_values_and_metadata() -> None:
    """Retain RawTeX identity in object data, indexes, and column labels."""
    raw_value = RawTeX(r'$\checkmark$', fallback='yes')
    raw_index = RawTeX(r'$\alpha$', fallback='alpha')
    raw_column = RawTeX(r'$R^2$', fallback='R squared')
    df_data = pd.DataFrame(
        [[raw_value]],
        index=pd.Index([raw_index], name=RawTeX(r'$i$')),
        columns=pd.Index([raw_column]),
        dtype=object,
    )

    table = Table(df_data)
    result = str(table)

    assert table.data[0, 0] is raw_index
    assert table.data[0, 1] is raw_value
    assert r'$i$' in result
    assert r'$R^2$' in result
    assert r'$\alpha$' in result
    assert r'$\checkmark$' in result

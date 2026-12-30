"""Lazy pandas DataFrame metadata adapter.

Author: Richard Foltyn
"""

from typing import Any

import numpy as np
import pandas as pd
from pandas.api import types as ptypes

from ._model import MISSING, AdaptedInput
from .components import HeadCell
from .content import RawTeX


def adapt_dataframe(df: Any) -> AdaptedInput:
    """
    Adapt a pandas DataFrame while preserving labels and scalar objects.

    Parameters
    ----------
    df
        pandas DataFrame input.

    Returns
    -------
    Adapted values and inferred metadata.
    """
    body = df.to_numpy(dtype=object)
    body = _normalize_missing(body)
    headers = _column_headers(df.columns)
    dtype_hints = [_dtype_hint(dtype) for dtype in df.dtypes]

    row_labels = None
    row_header: list[Any] = []
    if not _is_unnamed_default_index(df.index, len(df)):
        row_labels = _index_values(df.index)
        if isinstance(df.index, pd.MultiIndex):
            row_header = [name if name is not None else '' for name in df.index.names]
        else:
            row_header = [df.index.name if df.index.name is not None else '']

    return AdaptedInput(
        body=body,
        headers=headers,
        row_labels=row_labels,
        row_header=row_header,
        dtype_hints=dtype_hints,
    )


def _normalize_missing(values: np.ndarray) -> np.ndarray:
    """
    Replace pandas missing scalars with the internal marker.

    Parameters
    ----------
    values
        Object array containing pandas scalar values.

    Returns
    -------
    Copied object array with normalized missing values.
    """
    result = np.array(values, dtype=object, copy=True)
    for index, value in np.ndenumerate(result):
        if isinstance(value, RawTeX):
            continue
        missing = pd.isna(value)
        if isinstance(missing, (bool, np.bool_)) and bool(missing):
            result[index] = MISSING
    return result


def _is_unnamed_default_index(index: Any, nrow: int) -> bool:
    """
    Return whether an index is exactly the suppressible default index.

    Parameters
    ----------
    index
        DataFrame row index.
    nrow
        Number of DataFrame rows.

    Returns
    -------
    Whether ``index`` is an unnamed default ``RangeIndex``.
    """
    return (
        isinstance(index, pd.RangeIndex)
        and index.name is None
        and index.start == 0
        and index.stop == nrow
        and index.step == 1
    )


def _index_values(index: Any) -> np.ndarray:
    """
    Convert a simple or hierarchical index to a two-dimensional array.

    Parameters
    ----------
    index
        Simple index or row ``MultiIndex``.

    Returns
    -------
    Object array with one column per index level.
    """
    if isinstance(index, pd.MultiIndex):
        values = np.empty((len(index), index.nlevels), dtype=object)
        for i, labels in enumerate(index.tolist()):
            values[i, :] = labels
    else:
        values = np.asarray(index.to_numpy(dtype=object), dtype=object).reshape(-1, 1)
    return _normalize_missing(values)


def _column_headers(columns: Any) -> list[list[Any]]:
    """
    Build header rows, including prefix-aware MultiIndex spans.

    Parameters
    ----------
    columns
        Simple column index or column ``MultiIndex``.

    Returns
    -------
    Header rows containing cells in their original column order.
    """
    if not isinstance(columns, pd.MultiIndex):
        return [[HeadCell(value) for value in columns.tolist()]]

    labels = columns.tolist()
    rows: list[list[Any]] = []
    for level in range(columns.nlevels):
        cells: list[Any] = []
        start = 0
        while start < len(labels):
            stop = start + 1
            prefix = labels[start][: level + 1]
            while stop < len(labels) and labels[stop][: level + 1] == prefix:
                stop += 1
            cells.append(HeadCell(labels[start][level], span=stop - start))
            start = stop
        rows.append(cells)
    return rows


def _dtype_hint(dtype: Any) -> bool | None:
    """
    Translate a pandas dtype into a numeric classification hint.

    Parameters
    ----------
    dtype
        pandas column dtype.

    Returns
    -------
    ``True`` for numeric dtypes, ``False`` for known nonnumeric dtypes, and ``None``
    when scalar inspection is required.
    """
    if ptypes.is_bool_dtype(dtype):
        return False
    if ptypes.is_numeric_dtype(dtype):
        return True
    if ptypes.is_object_dtype(dtype):
        return None
    return False

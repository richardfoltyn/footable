"""Input dispatch and generic array adaptation.

Author: Richard Foltyn
"""

from collections.abc import Sequence
from typing import Any, Protocol

import numpy as np
from numpy.typing import ArrayLike

from ._model import AdaptedInput


class DataFrameLike(Protocol):
    """Dependency-free subset of the pandas DataFrame array interface."""

    def to_numpy(self, *, dtype: Any = ...) -> np.ndarray:
        """
        Return the frame values as an array.

        Parameters
        ----------
        dtype
            Requested array dtype.

        Returns
        -------
        Array containing the frame values.
        """
        ...


TableData = ArrayLike | DataFrameLike | Sequence[Any]


def adapt_input(data: TableData) -> AdaptedInput:
    """
    Dispatch input adaptation without importing pandas for ordinary arrays.

    Parameters
    ----------
    data
        Array-like or DataFrame-like table input.

    Returns
    -------
    Adapted values and inferred metadata.

    Raises
    ------
    ValueError
        If the input cannot be converted to an object array.
    """
    if _is_pandas_dataframe(data):
        from ._pandas import adapt_dataframe

        return adapt_dataframe(data)

    try:
        array = np.asarray(data, dtype=object)
    except (TypeError, ValueError) as err:
        raise ValueError('Data must be a non-empty two-dimensional array') from err
    array = np.atleast_2d(array)
    return AdaptedInput(body=array)


def _is_pandas_dataframe(value: object) -> bool:
    """
    Identify a DataFrame from its class hierarchy without importing pandas.

    Parameters
    ----------
    value
        Input object to inspect.

    Returns
    -------
    Whether the class hierarchy contains the pandas ``DataFrame`` class.
    """
    return any(
        cls.__name__ == 'DataFrame'
        and (cls.__module__ == 'pandas' or cls.__module__.startswith('pandas.'))
        for cls in type(value).__mro__
    )

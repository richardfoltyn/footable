"""Backend-neutral scalar classification and cell formatting.

Author: Richard Foltyn
"""

from numbers import Integral, Real
from typing import Any

import numpy as np

from ._model import MISSING, FormattedCell
from .components import Column
from .content import RawTeX


def is_missing(value: Any) -> bool:
    """
    Return whether a scalar is a recognized missing value.

    Parameters
    ----------
    value
        Scalar to inspect.

    Returns
    -------
    Whether ``value`` is missing.
    """
    if value is MISSING or value is None:
        return True
    if isinstance(value, RawTeX):
        return False
    if isinstance(value, np.datetime64):
        return bool(np.isnat(value))
    try:
        return bool(np.isnan(value))
    except (TypeError, ValueError):
        return False


def is_real_number(value: Any) -> bool:
    """
    Return whether a scalar is a non-boolean real number.

    Parameters
    ----------
    value
        Scalar to inspect.

    Returns
    -------
    Whether ``value`` is real and non-boolean.
    """
    if isinstance(value, (bool, np.bool_)):
        return False
    if isinstance(value, Real):
        return True
    try:
        return bool(np.isscalar(value) and np.isreal(value))
    except TypeError:
        return False


def format_cell(
    value: Any,
    column: Column,
    nan_char: str | RawTeX | None,
) -> FormattedCell:
    """
    Format one value without applying backend-specific text encoding.

    Parameters
    ----------
    value
        Scalar input value.
    column
        Formatting specification for the rendered column.
    nan_char
        Replacement content for missing values.

    Returns
    -------
    The semantic formatted cell.

    Raises
    ------
    TypeError
        If the format specification cannot be applied to the value type.
    ValueError
        If the format specification is invalid for the value.
    OverflowError
        If formatting an integer requires an unsupported floating-point conversion.
    """
    if isinstance(value, RawTeX):
        fallback = value.fallback if value.fallback is not None else value.text
        return FormattedCell(text=fallback, tex_override=value.text)

    if is_missing(value):
        replacement: str | RawTeX = 'nan' if nan_char is None else nan_char
        if isinstance(replacement, RawTeX):
            fallback = (
                replacement.fallback
                if replacement.fallback is not None
                else replacement.text
            )
            return FormattedCell(
                text=fallback,
                tex_override=replacement.text,
                missing=True,
            )
        return FormattedCell(text=str(replacement), missing=True)

    real = is_real_number(value)
    negative = False
    magnitude = value
    if real:
        try:
            negative = bool(value < 0)
            if negative or value == 0:
                magnitude = abs(value)
        except (TypeError, ValueError):
            negative = False

    if column.coerce_text:
        magnitude = str(magnitude)
    try:
        text = format(magnitude, column.fmt)
    except OverflowError:
        if isinstance(magnitude, Integral) and column.fmt == 'g':
            text = str(magnitude)
        else:
            raise
    return FormattedCell(text=text, negative=negative)

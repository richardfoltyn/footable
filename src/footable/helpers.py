"""
Utility functions for working with collections.

This work is licensed under CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/

Author: Richard Foltyn
"""

from collections.abc import Iterable
from typing import Any, Literal, overload


@overload
def anything_to_list(value: Any, force: Literal[True]) -> list[Any]: ...


@overload
def anything_to_list(
    value: Any, force: Literal[False] = False
) -> list[Any] | None: ...


@overload
def anything_to_list(value: Any, force: bool) -> list[Any] | None: ...


def anything_to_list(value: Any, force: bool = False) -> list[Any] | None:
    """
    Covert a given value to a list (with potentially only one element).

    Parameters
    ----------
    value
    force
        If true, return empty list even if input object is None

    Returns
    -------
    Input data converted to a list.
    """
    # Quick exit
    if isinstance(value, list):
        return value

    items = None
    if value is not None:
        if isinstance(value, str):
            # Treat string separately to prevent it being split into separate
            # characters, as a string is also Iterable
            items = [value]
        elif isinstance(value, Iterable):
            items = []
            items.extend(value)
        else:
            items = [value]

    if force and items is None:
        items = []

    return items


@overload
def anything_to_tuple(value: Any, force: Literal[True]) -> tuple[Any, ...]: ...


@overload
def anything_to_tuple(
    value: Any, force: Literal[False] = False
) -> tuple[Any, ...] | None: ...


@overload
def anything_to_tuple(value: Any, force: bool) -> tuple[Any, ...] | None: ...


def anything_to_tuple(value: Any, force: bool = False) -> tuple[Any, ...] | None:
    """
    Covert a given value to a tuple (with potentially only one element).

    Parameters
    ----------
    value
    force
        If true, return empty tuple even if input object is None

    Returns
    -------
    Input data converted to a tuple.
    """
    # quick exit
    if isinstance(value, tuple):
        return value

    items = None
    if value is not None:
        if isinstance(value, str):
            # Treat string separately to prevent it being split into separate
            # characters, as a string is also Iterable
            items = (value,)
        elif isinstance(value, Iterable):
            items = tuple(value)
        else:
            items = (value,)

    if force and items is None:
        items = ()

    return items

"""
Alignment enumeration for table columns.

This work is licensed under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/

Author: Richard Foltyn
"""

from __future__ import annotations

from enum import Enum


class Alignment(Enum):
    """Alignment options for table columns."""

    left = 1
    center = 2
    right = 3

    @classmethod
    def parse(cls, value: Alignment | str | int) -> Alignment:
        """
        Parse a value into an Alignment instance.

        Parameters
        ----------
        value
            The value to parse. Can be an Alignment instance, a string, or an integer.

        Returns
        -------
        The parsed Alignment instance.

        Raises
        ------
        ValueError
            If the value cannot be parsed.
        TypeError
            If the value has an unsupported type.
        """
        str_to_align = {
            'l': cls.left,
            'c': cls.center,
            'r': cls.right,
        }

        if isinstance(value, cls):
            return value
        elif isinstance(value, str):
            if not value:
                raise ValueError('Invalid alignment string: empty string')
            s = value[0]
            try:
                return str_to_align[s]
            except KeyError as err:
                raise ValueError(f'Invalid alignment string: {s}') from err
        elif isinstance(value, int):
            return cls(value)
        else:
            raise TypeError(f'Invalid alignment value: {value}')

    def __str__(self) -> str:
        """
        Return the string representation of the alignment.

        Returns
        -------
        The string representation ('l', 'c', or 'r').

        Raises
        ------
        ValueError
            If the enum value is invalid.
        """
        if self is Alignment.left:
            return 'l'
        elif self is Alignment.center:
            return 'c'
        elif self is Alignment.right:
            return 'r'
        raise ValueError('Invalid Alignment value')

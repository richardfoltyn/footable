"""Semantic content values supported by table renderers.

Author: Richard Foltyn
"""

from dataclasses import dataclass
from string import Formatter
from typing import Any, Self

_STRICT_ESCAPE_MAP = {
    '#': r'\#',
    '$': r'\$',
    '%': r'\%',
    '&': r'\&',
    '_': r'\_',
    '{': r'\{',
    '}': r'\}',
    '~': r'\textasciitilde{}',
    '^': r'\textasciicircum{}',
    '\\': r'\textbackslash{}',
}


@dataclass(frozen=True, slots=True)
class RawTeX:
    """
    Represent trusted TeX content and its backend-neutral fallback.

    Attributes
    ----------
    text
        TeX emitted verbatim by TeX renderers.
    fallback
        Display text for renderers that cannot use TeX. If omitted, renderers may use
        ``text`` as literal display text.
    """

    text: str
    fallback: str | None = None

    @classmethod
    def from_plain_text(cls, text: str) -> Self:
        """
        Construct trusted TeX that reproduces plain text in TeX text mode.

        Every TeX-special character is escaped. The original text becomes the
        backend-neutral fallback.

        Parameters
        ----------
        text
            Plain text to encode without interpreting macros or placeholders.

        Returns
        -------
        Raw TeX containing the encoded text and its original fallback.
        """
        return cls(text=_escape_tex_text(text), fallback=text)

    @classmethod
    def from_template(
        cls,
        template: str,
        /,
        *args: object,
        fallback: str | None = None,
        **kwargs: object,
    ) -> Self:
        """
        Construct trusted TeX from a template and escaped substitutions.

        The template is trusted TeX and follows :meth:`str.format` syntax. Each
        substitution is formatted first and then encoded as plain TeX text. Literal
        TeX braces must therefore be doubled. Nested :class:`RawTeX` substitutions are
        rejected so trusted dynamic content remains explicit at the call site.

        Parameters
        ----------
        template
            Trusted TeX containing positional or named replacement fields.
        *args
            Plain positional replacement values.
        fallback
            Optional backend-neutral display text for the complete fragment.
        **kwargs
            Plain named replacement values.

        Returns
        -------
        Raw TeX containing the interpolated fragment and optional fallback.

        Raises
        ------
        IndexError
            If a positional replacement field has no corresponding value.
        KeyError
            If a named replacement field has no corresponding value.
        TypeError
            If a replacement value is :class:`RawTeX` or cannot be formatted.
        ValueError
            If the template or a replacement format specification is invalid.
        """
        rendered = _ESCAPED_TEX_FORMATTER.vformat(template, args, kwargs)
        return cls(text=rendered, fallback=fallback)


class _EscapedTeXFormatter(Formatter):
    """Format template fields as strictly encoded TeX text."""

    def convert_field(self, value: Any, conversion: str | None) -> Any:
        """
        Apply a conversion after rejecting nested trusted TeX.

        Parameters
        ----------
        value
            Replacement value selected by the formatter.
        conversion
            Requested conversion flag, if present.

        Returns
        -------
        Converted replacement value.

        Raises
        ------
        TypeError
            If ``value`` is already trusted TeX.
        """
        if isinstance(value, RawTeX):
            raise TypeError('RawTeX values cannot be interpolated into a TeX template')
        return super().convert_field(value, conversion)

    def format_field(self, value: Any, format_spec: str) -> str:
        """
        Format and strictly encode one replacement field.

        Parameters
        ----------
        value
            Replacement value selected by the formatter.
        format_spec
            Python format specification for the replacement.

        Returns
        -------
        Formatted replacement encoded as TeX text.

        Raises
        ------
        TypeError
            If ``value`` is already trusted TeX or cannot be formatted.
        ValueError
            If ``format_spec`` is invalid for ``value``.
        """
        if isinstance(value, RawTeX):
            raise TypeError('RawTeX values cannot be interpolated into a TeX template')
        text = super().format_field(value, format_spec)
        return _escape_tex_text(text)


def _escape_tex_text(text: str) -> str:
    """
    Encode plain text for TeX using strict one-pass escaping.

    Parameters
    ----------
    text
        Plain input text.

    Returns
    -------
    TeX-safe text.
    """
    return ''.join(_STRICT_ESCAPE_MAP.get(char, char) for char in text)


_ESCAPED_TEX_FORMATTER = _EscapedTeXFormatter()

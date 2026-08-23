# Footable examples

These scripts are small, executable references that use only Footable's supported
public API. Run them from the repository root:

```bash
uv run python examples/content.py
uv run python examples/structured_table.py
uv run python examples/dataframes.py
```

The DataFrame example requires the optional pandas dependency. It is available in the
repository's development environment or through `footable[pandas]` when installed.

## Content semantics

[`content.py`](content.py) demonstrates the three ways to provide table content:

```python
from footable import RawTeX

# Trusted TeX is emitted unchanged.
math_label = RawTeX(r'$R^2$', fallback='R squared')

# The complete value is plain text and every TeX-special character is escaped.
plain_label = RawTeX.from_plain_text('S&P 500_1')

# The template is trusted TeX; replacement values are formatted and escaped.
formatted_label = RawTeX.from_template(
    r'\textbf{{{label}}}: {share:.1%}',
    label='S&P 500_1',
    share=0.125,
    fallback='S&P 500_1: 12.5%',
)
```

Ordinary strings remain the preferred representation for ordinary table text.
`RawTeX.from_plain_text()` is useful when a `RawTeX` object is needed for composition
or when the value must bypass column formatting.

`RawTeX.from_template()` follows Python `str.format()` syntax. TeX braces in the
trusted template must be doubled. Replacement values cannot be `RawTeX`; construct the
complete trusted fragment directly when dynamic raw markup is required.

## Table structure

[`structured_table.py`](structured_table.py) demonstrates:

- Row labels.
- Layered and spanning headers.
- Per-column formats.
- Raw subheading content with an escaped substitution.
- Two-sided subheading rules and spacing.
- Body separators and line spacing.

## DataFrames

[`dataframes.py`](dataframes.py) demonstrates automatic adaptation of row and column
MultiIndexes, inferred spans and row-label headers, explicit formats, and pandas
missing values.

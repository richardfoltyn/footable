[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

# footable

_footable_ creates structured tables from NumPy arrays, nested sequences, and pandas
DataFrames. TeX is the default output backend, and custom renderers can consume the
same normalized table model.

Author: Richard Foltyn

## Requirements

- Python 3.13+
- NumPy 2.4+
- pandas 2.3+ for optional DataFrame support

Install DataFrame support with the `pandas` extra:

```bash
pip install 'footable[pandas]'
```

## Plain text and raw TeX

Ordinary strings are plain text. The TeX renderer safely escapes all TeX-special
characters in body values, row labels, headers, subheadings, and missing-value text.
Python formatting happens first and the resulting text is encoded exactly once. For
example, `.1%` formats `0.125` as `12.5%`, which TeX receives as `12.5\%`.

Use `RawTeX` for intentional TeX:

```python
from footable import RawTeX, Table

header = [RawTeX(r'$R^2$', fallback='R squared'), 'S&P 500']
data = [[0.5, '20%']]
table = Table(data, header=header)
print(table)
```

`RawTeX.text` is trusted and emitted without sanitization. Do not use it for untrusted
input. `RawTeX.fallback` provides backend-neutral display text to renderers that cannot
use TeX. Without a fallback, renderers may use the literal TeX text as display text.
Raw content bypasses column formatting because it is already formatted.

`RawTeX` also provides factories for fully escaped text and trusted templates with
escaped substitutions:

```python
plain = RawTeX.from_plain_text('S&P 500_1')
formatted = RawTeX.from_template(
    r'\textbf{{{label}}}: {share:.1%}',
    label='S&P 500_1',
    share=0.125,
    fallback='S&P 500_1: 12.5%',
)
```

`from_plain_text()` interprets the complete input literally, does not interpolate
placeholders, and automatically uses the original value as its fallback. Ordinary
strings remain preferable unless a `RawTeX` object is specifically needed or column
formatting must be bypassed.

`from_template()` treats the template as trusted TeX and formats and escapes every
substitution. It follows `str.format()` syntax, so literal TeX braces must be doubled.
`RawTeX` substitutions are rejected; construct the complete trusted fragment directly
when dynamic raw markup is required.

Code that temporarily needs the previous implicit-markup behavior can inject
`TeXFormat(text_mode='legacy')`. New code should use strict plain strings and explicit
`RawTeX` instead.

```python
from footable import Table
from footable.renderers import TeXFormat

table = Table([[r'$x$']], output_fmt=TeXFormat(text_mode='legacy'))
```

## DataFrames

`Table(df)` adapts a pandas DataFrame directly when the optional dependency is
installed:

- Simple columns become one header row.
- An unnamed default `RangeIndex` is suppressed. Named or nondefault indexes become
  row-label columns.
- A row `MultiIndex` becomes one row-label column per level, retaining repeated values
  and level names.
- A column `MultiIndex` becomes one header row per level. Only adjacent columns with
  equal prefixes are merged into spans; column order is never changed.
- Duplicate labels and object-valued `RawTeX` content are preserved.
- Nullable, categorical, boolean, datetime, and missing values use pandas dtype and
  missing-value semantics during adaptation.

Explicit metadata overrides are independent: `header=` replaces inferred column
headers, while `row_labels=` replaces inferred index labels. To suppress a meaningful
DataFrame index, call `df.reset_index(drop=True)` before constructing the table.

## Renderer injection

`output_fmt=None` selects the strict `TeXFormat` renderer. A custom renderer can be
injected through `output_fmt`; it must implement `render(model) -> str`. `Table`
validates the model, obtains the complete output, and then writes it once to a path or
text stream. This keeps output files unchanged when rendering fails.

## Examples

Executable examples for content semantics, structured tables, and DataFrame adaptation
are indexed in [`examples/README.md`](examples/README.md). They are designed as small
references for downstream projects and are exercised by the test suite.

## License

Unless stated otherwise in individual files, this work is licensed under
[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).

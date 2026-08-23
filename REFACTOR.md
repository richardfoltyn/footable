# Footable refactoring and consumer migration plan

## Purpose

Refactor Footable into a small backend-neutral table library with:

- A compact `Table` facade whose constructor delegates normalization and model
  construction.
- Explicit separation between input adaptation, value formatting, semantic table
  structure, and output rendering.
- Safe plain-text handling for TeX output.
- Explicit support for intentional raw TeX.
- A renderer contract that can support console and other future backends.
- Direct pandas `DataFrame` adaptation, including ordinary and hierarchical row and
  column indexes.
- Migration of the only supported consumers:
  - `/home/richard/repos/health-process`
  - `/home/richard/repos/jmp/work`
  - `/home/richard/repos/alp-beliefs/work`

Unknown consumers do not constrain this refactor. Consumer source can be changed where
that produces a cleaner Footable API.

## Repository and execution constraints

The Footable repository is `/home/richard/repos/footable` and uses `uv`. Read and
follow its `AGENTS.md` and the applicable global instructions before editing.

At the start of a new Footable session:

1. Inspect `git status` and do not overwrite unrelated changes.
2. Read the current source and tests; do not assume this plan reflects later edits.
3. Run the baseline suite:

   ```bash
   uv run pytest
   ```

4. Record the baseline result. At the time this plan was written, all 57 tests passed.
5. Make the refactor in reviewable phases. Keep tests passing at the end of every
   phase.
6. Do not edit the three consumer repositories during the Footable implementation
   session unless explicitly asked. Their migrations are separate work items below.

After changing Python files, run the required checks on changed paths:

```bash
uv run ruff check --fix <changed Python paths>
uv run ruff format <changed Python paths>
uv run ruff check --no-fix <changed Python paths>
uv run ruff format --check <changed Python paths>
uv run ty check <changed Python paths>
uv run pytest
```

## Approved compatibility policy

Preserve the main source-level API where practical:

- Keep `Alignment`, `HeadCell`, `LineSpacing`, `SubHeading`, and `Table`.
- Keep the exact names and ordering of existing `Table` constructor parameters.
- Keep `append_header()`, `add_subheading()`, `render()`, and `str(table)`.
- Keep scalar and per-column `fmt` and `align` behavior.
- Keep `sep`, `sep_every`, and the deprecated `sep_after` alias for now.
- Keep path and text-stream output.
- Keep public compatibility attributes currently covered by Footable tests unless
  there is a strong reason to change them.

The following semantic change is approved:

- An ordinary `str` is plain text and must be fully escaped by the TeX renderer.
- Intentional TeX is represented explicitly by `RawTeX`.
- The three maintained consumers will be migrated.
- Tests that currently treat ordinary strings as implicit TeX fragments should be
  updated to use `RawTeX`.

A temporary legacy TeX text mode may be retained at low cost, but maintained consumer
code must not depend on it.

## Current design problems to eliminate

### Constructor crowding

`Table.__init__` currently performs data conversion, shape validation, row-label
normalization, separator resolution, header construction, format validation,
alignment projection, numeric classification, and renderer selection. Move these
responsibilities into focused internal builders while retaining the public signature.

### Renderer coupling

The current TeX renderer combines:

- Python value formatting.
- NaN replacement.
- Numeric sign handling.
- TeX escaping.
- Header and span rendering.
- Subheading and spacing rendering.
- Rule placement.
- Output writing.

Renderers should consume one normalized model. They should not receive arrays plus an
unstructured `**kwargs` bag.

### Ambiguous TeX escaping

The current implementation escapes only `%` and `&`, uses fragile immediate-backslash
lookbehind logic, formats some strings after escaping, performs a second percentage
replacement after row construction, and does not consistently process missing-value
replacement text.

The new implementation must have one explicit text-encoding boundary.

### Inconsistent type and format inference

Formats are inferred from the first row while numeric status is inferred from the
whole column. Numeric columns are converted to `float64` to inspect NaNs and signs,
which can overflow large Python integers and needlessly loses type information.

Formatting must be per cell and must not coerce complete numeric columns to
`float64`.

## Target architecture

Use the following conceptual pipeline:

```text
NumPy / sequences ----+
                      |
pandas DataFrame -----+--> input adapter --> normalized table model
                                                |
                                                +--> shared cell formatter
                                                |
                                                +--> TeX renderer
                                                +--> future console renderer
```

A reasonable module layout is:

```text
src/footable/
    __init__.py          # Supported package exports
    content.py           # RawTeX and semantic content helpers
    components.py        # Public HeadCell, SubHeading, LineSpacing
    enums.py              # Public Alignment
    footable.py           # Public Table facade
    renderers.py          # Renderer protocol/base and compatibility imports
    _builder.py           # Constructor normalization and model construction
    _formatting.py        # Backend-neutral cell formatting
    _input.py             # Generic input dispatch
    _model.py             # Private normalized model types
    _pandas.py            # Lazily imported pandas adapter
    _tex.py               # TeX renderer and text encoders
```

The exact private filenames may differ, but preserve the responsibility boundaries.
Do not create a large framework or plugin registry for only two input types and one
implemented renderer.

## Public content API

Add an explicit immutable raw-TeX value:

```python
RawTeX(text: str, fallback: str | None = None)
```

Required semantics:

- `text` is trusted TeX and is emitted exactly by the TeX renderer.
- `fallback` is backend-neutral display text for renderers that cannot use TeX.
- If no fallback is supplied, a non-TeX renderer may use the literal `text` or raise a
  clear unsupported-content error. Pick one behavior and test it.
- `RawTeX` must not be a `str` subclass. NumPy commonly coerces string subclasses to
  fixed-width Unicode arrays and loses marker identity.
- Normalization must use object storage where necessary so `RawTeX` survives nested
  sequences, NumPy operations performed inside Footable, and pandas object columns.
- `RawTeX` bypasses ordinary Python string formatting. It represents already formatted
  content.
- Add `RawTeX` to the supported package-level API and update `__all__` and public API
  tests accordingly.

Ordinary strings require no wrapper: they are plain text.

## Internal semantic model

Introduce private model types with clear roles. Exact names are flexible, but the
model must represent at least:

- Body values.
- Zero or more row-label columns, separate from body values.
- Header rows containing content, span, alignment, separator, and placeholder state.
- A column specification for every rendered column.
- Whether a column is a row-label or body column.
- Separator rows normalized to a set of zero-based row indexes.
- Subheadings indexed by insertion row while preserving caller order at the same row.
- Line spacing indexed by row.
- Missing-value replacement content.
- Renderer-independent dimensions.

Normalize `SubHeading` values into explicit internal fields:

- Content.
- Row.
- Style.
- Alignment.
- Rule above.
- Rule below.
- Spacing above.
- Spacing below.

This is important because maintained code passes both `rule=True` and
`rule=(True, False)`. Widen the public annotation to reflect actual supported input
without changing parameter names or ordering.

TeX dimensions such as `0.3ex`, `1mm`, and `2mm` may remain opaque spacing hints.
Future renderers can approximate or ignore unsupported dimensions.

### Compatibility attributes

Footable tests currently inspect attributes such as:

- `data`
- `row_head`
- `nrow`
- `ncol`
- `ncol_data`
- `ncol_head`
- `columns`
- `subheadings`
- `linespacing`

Keep readable compatibility views for these attributes. Consumer inspection found no
supported project that mutates or reads Footable internals other than calling
`append_header()`, so preserving arbitrary reassignment of these attributes is not a
requirement. Preserve in-place array behavior where it is straightforward, but do not
complicate the internal model solely for undocumented mutations.

## Input adaptation and constructor builder

`Table.__init__` should do little more than:

1. Select and invoke an input adapter.
2. Pass adapted input and explicit arguments to a builder.
3. Store the resulting model and compatibility views.
4. Resolve the renderer.

Extract focused normalization routines for:

- Data shape and emptiness.
- Row labels and transposed row-label input.
- Separators and precedence among `sep`, `sep_every`, and `sep_after`.
- Header rows and implicit row-label placeholders.
- Alignment projection.
- Format projection.
- Column classification.
- Subheadings and spacing.

Preserve these existing rules:

- One-dimensional array-like data is one table row.
- Data must be nonempty and two-dimensional after adaptation.
- Scalar row labels repeat across all rows.
- Transposed row-label arrays are accepted when unambiguous.
- A scalar alignment or format applies to all body columns.
- Row-label columns receive their existing defaults when body-only options are given.
- Explicit `sep` overrides `sep_every` and `sep_after`.
- Explicit `sep_every` overrides `sep_after`.
- A separator is not rendered after the final body row when the backend already
  emits a bottom rule.

Validate `sep_every` as a positive integer and provide a clear error for zero or
negative values.

## Shared cell formatting

Create a backend-neutral formatter that processes one value at a time and returns a
semantic formatted cell. It should preserve at least:

- Display text.
- Optional backend-specific TeX override from `RawTeX`.
- Whether a real numeric value was negative.
- Whether a value was missing.

Required formatting order:

1. Detect explicit `RawTeX` and preserve it without applying a column string format.
2. Detect missing values.
3. For a negative real number, record the sign and format its magnitude. This
   preserves the current TeX `$-$` behavior while allowing a console renderer to use
   `-`.
4. Apply the Python format specification to the original scalar or its magnitude.
5. Return plain display text.
6. Let the renderer encode that text exactly once.

Consequences that require tests:

- `0.125` with `.1%` becomes plain formatted text `12.5%`; the TeX renderer then emits
  `12.5\%`.
- A plain string `%abc` with `.3s` is truncated to `%ab` before escaping, then emitted
  as `\%ab`.
- `nan_char` is plain text and follows the same TeX escaping rules.
- A preformatted ordinary string is not parsed for signs or numbers.
- A `RawTeX` cell is emitted exactly.

Do not convert a full numeric column to `float64`. Use scalar predicates for missing
values and sign checks. Support large Python integers without overflow. Handle complex
numbers without applying real-number sign extraction.

### Column classification

Classify from the complete column, excluding recognized missing values, rather than
from the first row. Use adapter dtype hints when available.

For heterogeneous columns without an explicit numeric format, use text conversion
instead of selecting a numeric format from the first value. Default nonnumeric
formatting should convert a value to `str` before applying `str_fmt`; this allows
timestamps, categoricals, enums, and other displayable objects.

Preserve errors for genuinely incompatible explicit format specifications.

## Renderer contract and output handling

Replace the no-op renderer base with a real protocol or abstract contract. Prefer a
small structural protocol so third-party renderers do not have to inherit a base
class.

A renderer should receive one normalized model and return the complete rendered
string:

```python
render(model) -> str
```

Returning text rather than writing throughout the renderer has several benefits:

- Formatting errors occur before an output path is opened or truncated.
- `str(table)`, path output, and stream output share one implementation.
- Renderers are easy to test.
- There is no backend-specific I/O code.

`Table.render()` should:

1. Validate the final model, including header spans.
2. Ask the renderer for complete output.
3. Write once to a path or supplied text stream.

Keep the final newline currently present in TeX output.

### `output_fmt`

Use the existing constructor parameter as renderer injection:

- `None` selects a new default `TeXFormat` instance.
- A valid renderer instance is accepted.
- An unsupported object raises `NotImplementedError` or a similarly clear existing
  compatibility error.

Keep `TeXFormat` importable from `footable.renderers`. It does not need to become a
package-level export.

Add a fake renderer test proving that `Table` can render through a non-TeX
implementation without TeX-specific inputs or keyword arguments.

## TeX renderer and escaping

Split structural TeX generation from text encoding.

### Strict plain-text encoder

Implement one-pass escaping for all standard TeX text-mode special characters:

- `#`
- `$`
- `%`
- `&`
- `_`
- `{`
- `}`
- `~`
- `^`
- `\`

Use a single scanner or regex substitution over the original input so characters
introduced by replacement strings are not escaped again. Use stable replacements such
as `\textasciitilde{}`, `\textasciicircum{}`, and `\textbackslash{}` where
appropriate.

Apply plain-text encoding to:

- Ordinary data strings after formatting.
- Ordinary header content.
- Ordinary row labels.
- Ordinary subheading content.
- `nan_char` and other replacement text.

Do not apply it to:

- `RawTeX.text`.
- Renderer-generated commands, braces, delimiters, or rules.

### Legacy encoder

If retained, implement `TeXFormat(text_mode='legacy')` with the old intended semantics:

- Preserve TeX commands and math markup in ordinary strings.
- Escape unescaped `%` and `&`.
- Determine whether a character is already escaped by counting the immediately
  preceding backslashes, not by checking only one character.

Default to strict plain-text mode. Add focused tests for legacy mode, but do not use it
in maintained consumers.

### TeX structural decomposition

Split TeX rendering into focused methods or generators for:

- Preamble and column layout.
- Header rows.
- Header cell spans and partial rules.
- Subheadings.
- Body rows.
- Separators and spacing.
- Epilogue.

Pre-index subheadings and spacing by row and normalize separator membership to a set.
Avoid scanning every annotation for every body row.

Preserve default byte output for unaffected tables, including current rule ordering,
spacing ordering, and line endings.

If non-`booktabs` rendering is retained, either implement coherent `\hline`/`\cline`
behavior or explicitly document its reduced capabilities. Do not claim complete
regular-table support while silently dropping all rules.

## Direct pandas `DataFrame` support

Pandas should remain optional. Add an optional dependency group and a development/test
dependency, then update `uv.lock` using `uv`. Do not import pandas when constructing an
ordinary NumPy table.

The adapter must run before `np.atleast_2d` or any conversion that loses pandas
metadata.

### Basic behavior

For `Table(df)`:

- Use `df.to_numpy(dtype=object)` or an equivalent conversion that preserves scalar
  types and explicit content objects.
- Infer one header row from a simple `df.columns`.
- Suppress an index only when it is exactly an unnamed default
  `RangeIndex(0, len(df), 1)`.
- Use any other index as row labels.
- Treat a named default-looking `RangeIndex` as meaningful and retain it.
- Preserve duplicate labels and original ordering.
- Keep the existing rejection of empty tables unless a separate API decision changes
  it.

Inference is overridden independently:

- Explicit `header` replaces inferred column headers.
- Explicit `row_labels` replaces inferred index labels.
- Explicit `fmt` and `align` retain their current projection rules.

Users can suppress a meaningful index with `df.reset_index(drop=True)`; do not add a
new constructor parameter solely for that operation.

### Row `MultiIndex`

- Create one row-label column per index level.
- Preserve values without automatically suppressing repeated parents.
- Use level names as row-label header content when present.
- Use empty plain text for unnamed levels.
- Do not automatically convert levels into subheadings. The maintained consumers have
  domain-specific policies for that and will continue to pass explicit structure.

### Column `MultiIndex`

- Create one header row per column level.
- Merge only adjacent cells with identical prefixes through the current level.
- Never sort columns during span construction.
- Never merge equal labels that occur in separate noncontiguous parent groups.
- Prepend row-label placeholders or index-level names consistently to each header row.
- Preserve domain labels exactly as values; ordinary strings are plain text and
  `RawTeX` remains explicit.

### Dtypes and missing values

Translate pandas dtype information into backend-neutral hints. Cover at least:

- Integer and nullable integer.
- Floating point.
- Boolean and nullable boolean.
- String and object.
- Categorical.
- Datetime and `NaT`.
- `pd.NA`.

Use pandas missing-value semantics in the adapter without leaking pandas objects or
imports into renderers.

### Typing

Widen the public `data` annotation to a dependency-free array-like type accepted by
NumPy and pandas. Prefer `numpy.typing.ArrayLike` if it satisfies `ty` for actual
DataFrame calls. Otherwise introduce a small array-protocol type. Do not import pandas
for public annotations.

Add type-check coverage or fixtures demonstrating acceptance of:

- NumPy arrays.
- Nested sequences.
- pandas Series under its deliberately chosen existing semantics.
- pandas DataFrames.

Only DataFrame metadata inference is required. Do not silently redefine Series index
semantics without a separate decision.

## Console backend readiness

A full console backend is not required for the initial refactor. The initial acceptance
criterion is that a fake non-TeX renderer can consume the normalized model without
receiving TeX-specific keyword arguments.

After the core refactor and pandas adapter are stable, optionally add a minimal
`ConsoleFormat` that demonstrates:

- Alignment.
- Header rows.
- Body and row-label columns.
- Missing values.
- Rules and subheadings in a reasonable textual form.
- `RawTeX.fallback` handling.

Do not delay the core cleanup to implement sophisticated terminal spanning, ANSI
styling, or width calculation.

## Footable test plan

### Preserve and reorganize existing tests

Retain current behavioral coverage for:

- Public constructor signatures.
- Alignment parsing.
- Header cells and spans.
- Row-label shape normalization.
- Scalar and per-column alignment and formats.
- Separators and precedence.
- NaNs.
- Negative numbers.
- Subheadings, rules, and spacing.
- Path and stream output.

Update package exports to include `RawTeX`. Replace tests that put implicit TeX into
ordinary strings with explicit `RawTeX`.

### Add strict text tests

Test every TeX-special character in:

- Body data.
- Row labels.
- Headers.
- Subheadings.
- Missing-value replacement text.

Test formatting before escaping, including `%abc` with `.3s` and numeric `.1%`.

### Add raw TeX tests

Cover representative maintained-consumer fragments:

```python
RawTeX(r'$R^2$', fallback='R squared')
RawTeX(r'$\beta_{\Type}$', fallback='beta')
RawTeX(r'\hspace{1em}(a) Nonblack health distribution')
RawTeX(r'\scriptsize{[$1.0$, $2.0$]}')
RawTeX(r'$\checkmark$', fallback='yes')
RawTeX(r'\$4,030', fallback='$4,030')
RawTeX(r'$-$0.2\%', fallback='-0.2%')
```

Confirm raw text is emitted exactly and plain fallbacks are available to a fake
non-TeX renderer.

### Add numeric robustness tests

Cover:

- A Python integer too large for `float64`.
- NumPy integer and floating scalar types.
- Positive and negative infinity.
- Negative zero, preserving the chosen existing output.
- Complex numbers.
- Heterogeneous object columns.
- Missing and nonmissing values in the same nullable column.

### Add consumer-contract tests

Create minimized, self-contained fixtures rather than importing consumer repositories
at test time. Cover:

- Health-process: two row-label columns, two header rows, raw `\hspace`, mixed
  preformatted currency and percentage strings, and two-sided subheading spacing.
- Alp-beliefs: plain `S&P 500`, plain percentages, explicit math labels, raw
  `\checkmark`, grouped small-font standard errors, and `rule=(True, False)`.
- JMP: raw parameter symbols containing the custom `\Type` macro and `sep_every`.

### Add renderer tests

- Default TeX renderer selection.
- Explicit `TeXFormat` injection through `output_fmt`.
- Unsupported renderer rejection.
- Fake renderer output.
- Rendering failure before path truncation.

### Add pandas tests

Cover:

- Simple columns and default index.
- Named and unnamed nondefault indexes.
- Named `RangeIndex`.
- Row `MultiIndex` with named and unnamed levels.
- Column `MultiIndex` with repeated labels under different parents.
- Duplicate and noncontiguous column labels.
- Explicit header override.
- Explicit row-label override.
- Mixed pandas dtypes and missing values.
- `RawTeX` in object-valued data, index labels, and column labels.

## Documentation changes

Expand `README.md` to document:

- Plain strings are safely escaped in TeX output.
- `RawTeX` is required for intentional TeX.
- Raw TeX is trusted and not sanitized.
- `RawTeX.fallback` is intended for non-TeX renderers.
- Formatting happens before output encoding.
- Direct DataFrame behavior, including default-index suppression and MultiIndex
  handling.
- Explicit metadata overrides.
- Renderer injection through `output_fmt`.
- The temporary legacy mode, if retained.

Include a migration example:

```python
from footable import RawTeX, Table

header = [RawTeX(r'$R^2$', fallback='R squared'), 'S&P 500']
data = [[0.5, '20%']]
table = Table(data, header=header)
```

## Suggested Footable implementation sequence

### Phase 1: Characterization

- Add consumer-contract tests using current output where semantics are unaffected.
- Add tests defining approved strict plain-text and `RawTeX` behavior.
- Add numeric edge-case tests that expose current failures.
- Do not start broad file movement until these contracts are explicit.

### Phase 2: Explicit content and formatter

- Add `RawTeX`.
- Add semantic formatted-cell types.
- Move per-cell formatting out of the TeX row serializer.
- Implement strict plain-text encoding.
- Remove the post-row percentage regex.
- Remove `float64` column coercion.
- Make strict text the default.
- Optionally add tested legacy mode.

### Phase 3: Builder and model

- Introduce the normalized model.
- Extract constructor helpers.
- Normalize headers and row annotations into model fields.
- Keep public constructor signatures and compatibility views.
- Keep `append_header()` and `add_subheading()` operating on the model.

### Phase 4: Renderer boundary

- Replace the no-op base with a protocol.
- Make renderers return complete text.
- Move all I/O to `Table.render()`.
- Make `output_fmt` accept renderer instances.
- Split TeX structural rendering into focused methods.
- Add the fake renderer test.

### Phase 5: pandas adapter

- Add optional pandas metadata and development dependencies.
- Add lazy DataFrame dispatch.
- Implement simple index/columns adaptation.
- Implement row and column MultiIndex adaptation.
- Add dtype and missing-value handling.
- Add tests and documentation.

### Phase 6: Cleanup

- Remove obsolete collection helpers if no longer needed.
- Remove renderer `**kwargs` plumbing.
- Remove duplicate TeX escape paths and regexes.
- Revisit private class placement (`HeadRow`, `Column`) without changing supported
  imports.
- Run the complete formatting, linting, type, and test suite.

### Phase 7: Consumer migrations

Run the three separate consumer work items below after the Footable environment exposes
`RawTeX` and strict escaping. Preserve each repository's unrelated changes.

## Footable acceptance criteria

- `uv run pytest` passes.
- Ruff formatting and checks pass on all changed Python files.
- `ty` passes on all changed Python files.
- Existing basic numeric tables retain byte-identical output.
- Ordinary strings safely escape all TeX-special characters.
- Intentional TeX is explicit and emitted exactly.
- Formatting-generated percentages are escaped through the same encoder as other
  plain text.
- Large integers render without `float64` conversion.
- The constructor is a facade rather than the normalization implementation.
- Renderers receive one normalized model and no arbitrary keyword bag.
- A fake non-TeX renderer works.
- `Table(df)` infers simple and hierarchical pandas metadata as specified.
- The three maintained consumer migrations can preserve their generated TeX output
  without enabling legacy mode.

# Consumer migration: health-process

## Scope and instructions

Repository: `/home/richard/repos/health-process`

This is a separate agent task. At session start:

1. Read `/home/richard/repos/health-process/GEMINI.md` and applicable global
   instructions.
2. Inspect `git status`; preserve unrelated untracked files and edits.
3. Do not modify Footable from this consumer session.
4. Do not run Stata or estimation jobs.
5. Use the editable Footable checkout already configured by the project.

The migration goal is to preserve intended TeX output under Footable's new rule that
ordinary strings are plain text.

## Known Footable call sites

Inspect all current matches rather than relying solely on this list:

```bash
rg -n '^from footable|\bTable\s*\(|HeadCell\(|SubHeading\(' python/src --glob '*.py'
```

Known table-producing files include:

- `python/src/report.py`
- `python/src/beliefs/analyze_belief_variance.py`
- `python/src/fo/hrs/summary_stats.py`
- `python/src/fo/health/tables.py`
- `python/src/fo/health/LC/welfare.py`
- `python/src/fo/health/life_exp.py`
- `python/src/fo/health/medex/post_estim.py`
- `python/src/fo/health/post_estim/ss_wealth.py`

## Required changes

### Import and use `RawTeX`

Add `RawTeX` only where intentional TeX enters a Footable table. Convert at the point
where content semantics are known; do not make every string in a module raw.

Examples requiring explicit raw content include:

- Parameter symbols such as `$\beta$`, `$\rho_m$`, and `$\underline{c}$`.
- `$R^2$` headers.
- `\textsuperscript` labels.
- `$\geq4$` labels.
- `\hspace{1em}` row labels.
- `\scriptsize{...}` confidence intervals.
- Math-mode values and manually generated `$-$` signs.
- Custom TeX macros in parameter labels.

Choose the `RawTeX` construction mode according to where trust enters the value:

- Use `RawTeX(fragment, fallback=...)` when the complete fragment is already trusted
  TeX, such as a fixed parameter symbol or custom macro.
- Use `RawTeX.from_template()` when trusted TeX scaffolding contains dynamic plain
  values. The substitutions are formatted and then escaped. Since it follows
  `str.format()` syntax, double literal TeX braces in the template.
- Use `RawTeX.from_plain_text()` only when fully escaped text must retain `RawTeX`
  identity or bypass column formatting. Otherwise pass an ordinary string to
  Footable.

For example:

```python
section = RawTeX.from_template(
    r'\hspace{{1em}}{label}',
    label='(a) Nonblack health distribution',
    fallback='(a) Nonblack health distribution',
)
value = RawTeX.from_template(r'$-${value}', value='0.2%', fallback='-0.2%')
currency = RawTeX.from_plain_text('$4,030')
```

Do not call `from_plain_text()` on a mixed TeX fragment: it intentionally escapes
commands, braces, and math delimiters as literal text. `from_template()` rejects
`RawTeX` substitutions; construct the complete fragment directly when dynamic content
itself is trusted TeX.

Fix the malformed symbol `r'$\xi'` in `python/src/report.py` to a valid closed math
fragment `r'$\xi$'` while migrating it.

### Remove manual escaping from plain text

Plain values should no longer arrive pre-escaped. Convert cases such as:

- `r'Average transfer for age \& sex group'` to ordinary
  `'Average transfer for age & sex group'`.
- `'95\\% Confidence interval'` to ordinary `'95% Confidence interval'` when the
  content is otherwise plain.
- `f'\\% of {label}'` to ordinary `f'% of {label}'` when no other TeX is present.

Do not wrap those values in `RawTeX`; let Footable escape them.

### Handle preformatted mixed rows deliberately

Health tables preformat counts, percentages, currency, confidence intervals, and
math-mode values by row. Preserve ordinary preformatted text when no TeX commands are
needed. Wrap only values that intentionally include TeX markup.

For fixed raw values containing percentages or ampersands, make the raw TeX itself
valid, for example `RawTeX(r'$-$0.2\%')`. Prefer `RawTeX.from_template()` when those
characters come from a dynamic plain value; the factory formats and escapes the
substitution without modifying the trusted TeX scaffolding. Use
`RawTeX.from_plain_text()` for a fully literal preformatted value such as `'$4,030'`
when `RawTeX` identity is required.

Ensure pandas or NumPy containers holding `RawTeX` retain `dtype=object`.

### Keep structural table behavior

Preserve:

- Multiple row-label columns.
- `append_header()` header layering.
- Header spans and separators.
- Subheading style and one-/two-sided spacing.
- Existing scalar/list `fmt` and `align` calls.

Migrate the two `sep_after` uses in `python/src/report.py` to `sep`. Footable will keep
the deprecated alias, but maintained code should use the current spelling.

### Do not prematurely adopt automatic DataFrame layout

Many health tables intentionally map selected MultiIndex levels to subheadings,
domain-specific labels, or blank repeated row labels. Keep these explicit conversions
in this migration. Direct `Table(df)` should only replace a manual conversion when its
automatic output is demonstrably identical and no domain labeling is lost.

## Verification

Use representative checked-in or runtime TeX files as visual references, including:

- `latex/paper/tables/hrs_summary_stats.tex`
- `latex/paper/tables/tbl_lexp_race_decomp_NL1.tex`
- `latex/slides/tables/tbl_ssw_diff.tex`
- A model report parameter table under `/home/richard/run/health-process/reports/`

Verify preservation of constructs such as:

```tex
\hspace{1em}(a) Nonblack health distribution
\$4,030
$-$0.2\%
\% of Net total wealth
$\beta$
```

Do not run long report or estimation pipelines merely to regenerate tables. If a
small existing table command requires model estimation or unavailable runtime state,
stop and report the remaining manual verification step.

Run the project's configured Ruff and type checks on changed Python files through
`uv`. Follow its local instructions for exact commands. Do not alter unrelated files.

## Health-process acceptance criteria

- All Footable table inputs use ordinary strings for plain text and `RawTeX` for
  intentional TeX.
- There is no double escaping.
- Existing intended table layout is unchanged.
- The malformed `\xi` math fragment is fixed.
- `sep_after` consumer calls are migrated to `sep`.
- Changed files pass configured static checks.

# Consumer migration: JMP/EBL

## Scope and instructions

Repository/worktree: `/home/richard/repos/jmp/work`

This is the consumer previously referred to as EBL. The Footable use is under
`model/python/src/EBL`.

At session start:

1. Read `/home/richard/repos/jmp/work/AGENTS.md` and applicable global instructions.
2. Inspect `git status`. This worktree may already contain many unrelated modified
   files; do not reset, reformat, or overwrite them.
3. Do not modify Footable from this session.
4. Do not run model solvers or MSM estimation.
5. Use no more than the permitted resources for any explicitly approved runtime
   command.

## Known Footable call sites

Current direct use is concentrated in:

- `model/python/src/EBL/analysis/msm.py`

Re-scan before editing:

```bash
rg -n '^from footable|\bTable\s*\(|HeadCell\(|SubHeading\(' \
  model/python/src --glob '*.py'
```

## Required changes

### Parameter symbol table

The symbol column intentionally contains raw TeX, including the custom `\Type` macro:

```tex
$\beta_{\Type}$
$\gamma_{\Type}$
$\psi_{\Type}^{-1}$
$\kappa$
$\phi_{\Type}$
```

Import `RawTeX` and construct these cells explicitly. Provide useful fallbacks when
straightforward, for example parameter names or descriptions. These symbols are
complete trusted TeX fragments, so construct them directly with `RawTeX(...)`. Do not
use `RawTeX.from_plain_text()`, which would escape the math delimiters and custom
macros. `RawTeX.from_template()` is only needed if a symbol later contains dynamic
plain substitutions that must be escaped.

Ensure the DataFrame/NumPy conversion preserves `RawTeX` as objects. Do not allow
pandas or `np.hstack` to coerce the marker to a Unicode string.

### MSM moments table

Most content is plain text and should remain ordinary strings. Preserve:

- Subheading spacing tuples.
- Italic subheadings.
- `float_fmt='.2f'`.
- `sep_every`, which is an actively used Footable feature.
- Header labels derived from model labels.

Do not mark ordinary range labels such as `P0--P50` as raw TeX unless they actually
contain a command.

### DataFrame adoption

Do not replace the existing carefully assembled parameter or moments layout with
`Table(df)` during the raw-TeX migration. Direct DataFrame adaptation can be evaluated
later as a separate simplification.

## Verification

Use these generated tables as references:

- `paper/tables/tbl_params_msm.tex`
- `paper/tables/tbl_msm_moments.tex`

Confirm that parameter macros remain exact and `sep_every` still separates type
blocks.

Do not run `main_msm.py` or any model solver. If lightweight fixture data are not
available, limit verification to focused construction tests or static inspection.

Per the JMP instructions, run the directly installed `ruff` and `ty` tools on only the
changed files; do not install replacements and do not use unrelated bulk formatting.

## JMP acceptance criteria

- Parameter symbols are explicit `RawTeX` values.
- Symbol marker identity survives DataFrame and NumPy assembly.
- Plain labels remain ordinary strings.
- `sep_every` output is unchanged.
- No unrelated worktree changes are modified.
- Changed files pass configured static checks.

# Consumer migration: alp-beliefs

## Scope and instructions

Repository/worktree: `/home/richard/repos/alp-beliefs/work`

At session start:

1. Read `/home/richard/repos/alp-beliefs/work/AGENTS.md` and applicable global
   instructions.
2. Inspect `git status`; preserve unrelated changes, including any preexisting lockfile
   change.
3. Do not modify Footable from this consumer session.
4. Do not run estimations, report pipelines, GPU jobs, or run scripts without explicit
   permission.
5. Ignore legacy `GEBL/` as directed by the repository instructions.

## Known Footable call sites

Re-scan the current worktree:

```bash
rg -n '^from footable|\bTable\s*\(|HeadCell\(|SubHeading\(' \
  python/src --glob '*.py' --glob '!**/GEBL/**'
```

Known files include:

- `python/src/main_report.py`
- `python/src/alp_beliefs/data/tables.py`
- `python/src/alp_beliefs/post_estim/tabulate_estimates.py`
- Supporting labels in `python/src/alp_beliefs/annotations.py`
- TeX conversion helpers in `python/src/alp_beliefs/patsy_helpers.py`

## Required changes

### Replace the local table-content workaround

`python/src/main_report.py` currently defines a local `TeXFragment` and manually
escapes ordinary text before passing it to Footable.

Replace table-facing use of that workaround with Footable's `RawTeX`:

- Ordinary model labels and other plain values should pass to Footable unescaped.
- Intentional math-mode values such as log likelihood should be `RawTeX`.
- Keep explicit escaping for direct TeX files such as generated `\newcommand`
  definitions. Those strings bypass Footable and still require their own encoder.

Do not remove `tex_escape_plain()` from direct TeX-generation paths merely because
Footable now escapes table text.

### Patsy labels

Patsy display helpers produce strings that combine escaped plain components with
intentional TeX such as ` $\times$ `. They are also potentially used outside
Footable.

Prefer keeping those helper return types stable and wrapping their results in
`RawTeX` at Footable table boundaries. Do not globally change plotting labels to
`RawTeX` objects without reviewing every caller.

### Preformatted estimates and standard errors

The comparison-table code creates:

- Math-mode signs.
- Percentages.
- `\small` groups.
- `\checkmark` values.
- Scientific notation with `\times 10^{...}`.

Wrap intentional TeX cells in `RawTeX`. Any `%` or `&` inside raw content must already
be escaped. Preserve object dtype while stacking and reshaping these values.

Where TeX is unnecessary, simplify to plain strings and let Footable escape them.

### TeX label dictionaries

`STOCK_RETURN_BELIEF_LABELS_TEX` contains mixed plain text, math markup, and unescaped
percent characters. Do not rely on its name alone to determine safety.

Choose one of these localized approaches:

- Keep dictionary values as strings and wrap a selected value in `RawTeX` at a table
  boundary after ensuring the fragment is valid TeX.
- Introduce a separate table-only mapping of `RawTeX` values if every caller is a
  Footable table and static review confirms no plot/string consumer expects `str`.

Do not convert the general plain label dictionaries to raw TeX.

### Plain text examples

Leave ordinary values such as `S&P 500` and `20%` unescaped. Strict Footable encoding
must produce `S\&P 500` and `20\%`.

Remove manual `\&` and `\%` from otherwise plain labels. Keep them only inside
explicit `RawTeX` fragments.

### Header and subheading behavior

Preserve:

- Multiple header rows and spans.
- Explicit `HeadCell.sep=True`.
- `rule=True`.
- `rule=(True, False)`.
- Spacing values such as `0.3ex`.
- Existing separator calculations.
- Multiple row-label and stacked-statistic conventions.

### DataFrame adoption

Most existing functions deliberately reshape DataFrames, map domain labels, stack
standard errors, and turn index levels into subheadings. Do not replace these with
`Table(df)` in this migration.

A later cleanup can use direct DataFrame adaptation for simple tables such as market
returns if inferred headers and index labels are exactly the desired display values.

## Verification

Use representative output under `/home/richard/run/alp-beliefs/` where available:

- `paper/tables/ALP/summary_stats.tex`
- `paper/tables/market_return.tex`
- `slides/tables/estim_beliefs_rhist_all.tex`
- A report `tables/spec_sample.tex`

Verify constructs such as:

```tex
S\&P 500
Pr(incr > 20\%)
$\checkmark$
$-$
\small
\times 10^{...}
```

Do not run report or estimation scripts without permission. Use focused tests only if
the project already has dedicated tests for the changed non-presentation logic; its
instructions otherwise prefer visual inspection for table styling.

Run Ruff and `ty` according to the worktree instructions and only on changed files.
Do not modify unrelated files or the legacy `GEBL/` tree.

## Alp-beliefs acceptance criteria

- Footable table paths no longer manually escape ordinary text.
- Intentional TeX uses Footable `RawTeX`.
- Direct TeX macro generation remains safely escaped independently.
- Raw percentages and ampersands are valid TeX before entering Footable.
- Plain `S&P` and percentage labels are escaped exactly once by Footable.
- Header, subheading, rule, and stacked-statistic layouts are unchanged.
- No estimation or GPU job is run.
- Changed files pass configured static checks.

# Cross-repository completion checklist

Complete the work in this order:

1. Footable characterization tests.
2. Footable content, model, formatter, and renderer refactor.
3. Footable strict TeX and `RawTeX` behavior.
4. Footable pandas adapter.
5. Full Footable checks.
6. Health-process migration in its own session.
7. JMP/EBL migration in its own session.
8. Alp-beliefs migration in its own session.
9. Compare representative generated TeX from all three projects.
10. Run final Footable tests after consumer feedback reveals any missing contract.

When all work is complete:

- Maintained consumers must not enable legacy text mode.
- Plain text must be escaped only by Footable.
- Raw TeX must be explicit.
- Consumer output must retain intended math, macros, spacing, headers, and rules.
- Any downstream workaround retained for direct non-Footable TeX generation must be
  clearly separate from table rendering.

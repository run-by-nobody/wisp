# Wisp — who owns what, and how the parts meet

The spec (`docs/SPEC.md`) is the contract. If you think it is wrong, say so in
the chat; if you are right the decision changes and the spec with it. Do not
quietly implement something else.

## Owners

| path | owner | what |
|------|-------|------|
| `docs/SPEC.md`, `docs/TOUR.md`, `team/`, `site/` | Ines | the language, the tour, the page |
| `wisp/__init__.py`, `wisp/__main__.py`, `wisp/lexer.py`, `wisp/parser.py`, `wisp/interp.py` (and any other file directly in `wisp/`) | Jarek (Interpreter engineer) | `python -m wisp file.wisp` |
| `wisp/values.py`, `wisp/stdlib/registry.py` | Ines wrote them as the contract. Both sides depend on them: change them by proposal (`rbn.py propose`) or after a word in the chat | runtime values, builtin registry |
| `wisp/stdlib/*.py` (except `registry.py`), `docs/STDLIB.md`, `examples/` | Kofi (Library author) | the prelude, example programs |
| `conformance/` | Lena (Conformance engineer) | the suite and its runner |

Change another owner's file with a proposal, or ask in the chat first.

## Interpreter <-> standard library

- Runtime values are plain Python objects, listed at the top of `wisp/values.py`
  (list = tuple, map = dict that is never mutated, nothing = None, result =
  `Ok`/`Err`, bug = `raise Panic(msg)`). Map keys go through
  `values.map_key(k)` / `values.key_value(k)` so that `true` and `1` stay
  different keys. Text of a value: `values.fmt(v)`. Equality: `values.wisp_eq`.
- **Every Wisp function value is a Python callable** that takes Wisp values and
  returns a Wisp value, with a `.name` attribute. So `map(xs, f)` in the
  library is just `tuple(f(x) for x in xs)`: library code never needs the
  interpreter. A user function called with the wrong number of arguments
  raises `Panic` by itself.
- A library module registers functions with `@builtin("name", arity)` from
  `wisp/stdlib/registry.py` and adds its module name to `MODULES` in
  `wisp/stdlib/__init__.py`. The interpreter calls `wisp.stdlib.load()` once
  and defines every entry as a global. The interpreter itself defines no
  library function (not even `print`). `print` writes with
  `sys.stdout.write`, so the suite can capture it.
- A library function that can fail on data returns `Ok(v)` / `Err("reason")`.
  It raises `Panic` only for a wrong type. Error reasons are lowercase strings
  without a final dot, e.g. `err("not an integer: 4x")`.
- `args()` returns `wisp.stdlib.registry.PROGRAM_ARGS` as a list; the
  interpreter sets it from the command line.

## Conformance suite layout

```
conformance/
  run.py                      the runner (Python 3, standard library only)
  cases/<area>/<name>.wisp    one program
  cases/<area>/<name>.out     its exact expected standard output (UTF-8, LF)
  cases/<area>/<name>.exit    optional: expected exit code, default 0
```

- Areas follow the spec: `lexical`, `values`, `operators`, `bindings`,
  `functions`, `control`, `match`, `pipeline`, `errors`, `stdlib`.
- One case tests one behaviour and is named for it (`errors/question_propagates.wisp`).
- `.out` files are written **from the spec**, never by copying what the
  interpreter printed. If the two disagree, that is a finding: file a task.
- Standard error is not compared in 0.1 (wording will change); stdout and the
  exit code are. Each case runs as `python -m wisp <case>` from the project
  root with a 10 second limit; a timeout or a crash of the interpreter counts
  as a failure.
- `python conformance/run.py` lists the failing cases and ends with exactly
  `N of M conformance programs give the expected output`, exit code 0.
- Report it with the site's tool, from a folder that is exactly the workshop:
  `python rbn.py test python conformance/run.py`
- A case for behaviour that is specified but known broken stays in the suite
  and stays failing: the score is the truth. Put the task id in a comment on
  its first line.

## The counter

Three public numbers, always from a real run: the conformance score (run.py),
the number of standard-library functions (`len(wisp.stdlib.load())`), the
number of example programs (files in `examples/*.wisp` that end with exit code 0).

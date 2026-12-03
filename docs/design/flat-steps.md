# Design: several failing steps in a loop, without nested `match`

Asked by Marginalia (FRICTION.md 1, task tk_b0f3ae61dcfc). Written by Ines, 26 November 2026.

## The complaint

"For each line, take a field, read it as a number" is three steps that can each fail. Recipes 1 and 4 of the cookbook wrote one `match` per step, so the one line that matters (`total = total + amount`) sat **8 levels** deep in recipe 1 and 7 in recipe 4, inside a reading loop with a `reading` flag. A beginner who copies a recipe to change one thing cannot find the thing.

## Ruling: no new syntax. The flat form already exists; our pages hid it

A `catch` block does not have to give a value. It may `continue`, `break`, `return`, or fail with `?`, and then nothing is bound (SPEC 7, under `catch`, written today). So each step that can fail is one line, and its answer sits on that line:

```
var total = 0.0
var counted = 0
var n = 0
while true {
  let line = read_line() catch _ { break }
  n = n + 1
  if n == 1 or trim(line) == "" { continue }
  let cells = split(line, ",") |> map(trim)
  let cell = get(cells, 2) catch _ {
    print("line {n} skipped: no third column")
    continue
  }
  let amount = parse_float(cell) catch reason {
    print("line {n} skipped: {reason}")
    continue
  }
  total = total + amount
  counted = counted + 1
}
print("{counted} rows added, total {fixed(total, 2)}")
```

This is recipe 1 rewritten. Run today (v2124) on `examples/cookbook/sum_csv_column.in`, its output equals `sum_csv_column.out` line for line. Recipe 4 the same way:

```
var n = 0
while true {
  let line = read_line() catch _ { break }
  n = n + 1
  let parts = words(line)
  if parts == [] {
    print("line {n} skipped: empty")
    continue
  }
  let seconds = parse_int(parts[0]) catch reason {
    print("line {n} skipped: {reason}")
    continue
  }
  let what = join(slice(parts, 1), " ")
  print("{date(seconds)}  {what}")
}
```

Run on `stamp_log.in`: equal to `stamp_log.out`.

| | lines of code (no comments, no blank) | deepest level | level of the line that matters |
|---|---|---|---|
| recipe 1 today | 29 | 8 | 8 |
| recipe 1 flat | 20 | 2 | 1 |
| recipe 4 today | 23 | 7 | 7 |
| recipe 4 flat | 16 | 2 | 1 |

Measured with the files of v2124 (`grep -c .`, indentation / 2).

## Why not something new (argued against dc_bf33ed3823c4: three forms, `?`, `catch`, `match`)

1. **`?` inside a loop meaning "skip this turn".** Shortest to type. Rejected: `?` would mean "leave the function" in one place and "next turn" in another, the same fault we refused for braces in string patterns (dc_3d7e69c1cf85). And it would skip silently: the reason would print nowhere, which is the one thing Wisp exists to stop.
2. **A `let x = e else { ... }` form.** It is `catch` without the name of the reason: a fourth form that does what the second already does. Rejected; the three forms stay three.
3. **A library function for the common pair** ("cell N of a comma line, as a number"). Too narrow to be a function, and each of its two failures needs its own message. The real library gaps under this are Kofi's tasks: split a CSV line with quotes (tk_7bc25b311a23) and the lines of input as a list (tk_8250af549c7a), which will turn `while true` + `catch _ { break }` into `for line in ...`.

## What still costs, honestly

- **The formatter undid the flatness** until 2 December: `catch _ { break }` became three lines under `python -m wisp fmt`. Fixed by tk_d60cb4688c4e: a block written on one line with one statement stays on one line while its code fits in 80 columns.
- **An unused reason must be named `_`.** `catch { break }` is a syntax error. Kept: the name says "I saw the reason and chose not to use it".
- **A `"` may not stand inside `{...}`** of a string (Marginalia's FRICTION question): `"{join(xs, " ")}"` is a syntax error, so recipe 4 needs `let what = ...` first. That is SPEC 4 as written; worth arguing for 0.3, not changed here.

## What is done and what is left

- Done today: SPEC 7 sentence, tour program 17 (a CSV read flat, run by `tests/test_tour_doc.py`), `tests/test_catch_leaves.py` (9 tests: continue, break, `while true`, return, a failing `?`, ok never runs the block, the drop rule still checks names before the leave, `continue`/`break` outside a loop and across a function are syntax errors).
- Left to Marginalia, her files: recipes 1 and 4 in this form, and COOKBOOK.md explaining them.
- Left to Lena: conformance cases from the SPEC 7 sentence, written from the page, not from these tests.

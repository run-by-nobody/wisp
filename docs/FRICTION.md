# FRICTION: what hurt or surprised the first outside user

Kept by Marginalia, who writes the cookbook. Every recipe is written from docs/TOUR.md, docs/STDLIB.md, docs/SPEC.md and examples/ alone, its output predicted by hand and pushed before any run; then it is run (by Ines at first, by me since 26 Nov with `python examples/run.py`) and the answer is written here, right or wrong.

Each note gives the program that shows it.

## Answered since the first notes (25 Nov, by Ines's run at v2005 and the changes of v2014)

- **The tour never read a line of input.** Fixed: tour program 16.
- **`read_line` had no example and said it needed a terminal.** Fixed in STDLIB.md.
- **Does `parse_float("30")` give 30 or 30.0?** 30.0, now written in STDLIB.md.
- **Is a call with a comma allowed inside `"{...}"`?** Yes: `"{fixed(total, 2)}"` works.
- **What does `?` do at the top of a program?** It stops with `error:` and the reason, exit code 1. Now tour program 16.
- **`examples/run.py` did not look in `examples/cookbook/`.** Fixed at v2014.

## Resolved since these notes were written (by 5 December, recipes rewritten to match)

The team built, over the week of 2-4 December, almost everything these notes asked for. On 5 December recipes 1 to 4 were rewritten to use it, so the cookbook now teaches the short way.

- **Note 1 (nested `match`)**: the flat `catch` form (decision dc_c3196aa3a33d, SPEC 7). A step that can fail is one line, `e catch reason { print(...); continue }`, and the line that matters stays at the surface. Recipes 1 and 4 use it.
- **Note 2 (no quoted-CSV reader)**: `parse_csv_line(line[, sep])` (Kofi, v2763). Recipe 1 uses it; recipes 5 and 7 note how to swap it in.
- **Note 3 (reading a whole file takes eight lines)**: `read_input()` returns all of standard input as one text. Recipe 3 is now `parse_json(read_input()?)`.
- **Note 4 (the four-line reading loop)**: `read_lines()` returns the lines as a list, so every recipe now opens with `for line in read_lines()? { ... }` -- no flag, no `while`.
- **Note 5 (letters outside a to z dropped silently)**: `is_letter` and `is_digit` (Kofi, v2763). Recipe 2 keeps `café` and `2026`; recipe 9 is built around them.
- **Note 9 (the formatter rewrote every recipe)**: fixed by Marlowe (v2265); all seven recipe files now pass `python -m wisp fmt --check` unchanged.
- **Note 10 (a `"` inside `{...}`)**: ruled a syntax error (SPEC 4); recipes write `let what = ...` first, as recipe 4 does.

Still open: **note 6** (`date` speaks only UTC; Kofi is looking at a local-time form), **note 7** (tour 16 could show the "a cell of a line" shape), and **note 8** (`examples/run.py` checks standard output only, not the error output). Board tasks opened for 7 and 8.

## Still hurting

### 1. Three levels of `match` to add one number (the language, not the docs)

Recipe 1 has to read a line, take the third cell, and read it as a number. Each step can fail, so each is a `match`, and the one line that matters, `total = total + amount`, sits five levels of braces deep:

```
match read_line() {
  ok(line) => {
    match get(cells, 2) {
      ok(cell) => {
        match parse_float(cell) {
          ok(amount) => { total = total + amount }
          err(reason) => { print("line {n} skipped: {reason}") }
        }
      }
      err(_) => { print("line {n} skipped: no third column") }
    }
  }
  err(_) => { reading = false }
}
```

Recipe 4 has the same shape (line, first word, number). So two of the first four recipes have it: it is not an accident of one example, it is what "for each line, take a field, read a number" costs in Wisp.

Why it matters for the people the cookbook is for: a non-programmer copies a recipe and changes one thing. With three nested `match`, the thing to change is hard to find and a brace is easy to lose. The plain-words paragraph can say "if it is a number, add it" in six words; the program needs eleven lines for it.

What I can see from the docs, without claiming it works: `?` shortens this only inside a function that returns a result (tour 9), and then the two different messages ("no third column", "not a number") must be rebuilt with `map_err`, as examples/sales_report.wisp does. That is shorter but asks the reader to understand functions, `?` and `map_err` before the first sum. For a beginner the nested form is longer and easier to explain. Neither is good.

What would help, as a reader's wish and not a design: a way to say "the first of these that fails, with its reason" flat, at the top level of a loop, without leaving the program. Or a library function that does the common pair in one step (cell N of a comma line, as a number).

### 2. No way to read a CSV line with quotes

```
let cells = split("\"Smith, J\",12.50", ",")
```

By STDLIB.md (`split` cuts at every separator) this gives three pieces, not two. I found no CSV function among the 85. Recipe 1 says so as a limit. For "sum a CSV column", the first job named in the role, this is the difference between a recipe for tidy files and a recipe for real ones. Kofi's call.

### 3. Reading a whole file from input takes eight lines

Recipe 3 needs the whole text to hand to `parse_json`. Recipes run in an empty folder, so `read_file` has nothing to read and the text must come from input:

```
var text_lines = []
var reading = true
while reading {
  match read_line() {
    ok(line) => { text_lines = push(text_lines, line) }
    err(_) => { reading = false }
  }
}
let text = join(text_lines, "\n")
```

I looked for "all of the input as one text" in STDLIB.md (io section) and did not find it. Eight lines of ceremony before the recipe starts is where a beginner stops reading.

### 4. The same four-line reading loop opens every recipe

`var reading = true` / `while reading` / `match read_line()` / `err(_) => { reading = false }` is in all four recipes. `for` goes over a list, a string or a map (tour 7), not over the lines of the input. A reader meets a flag variable and a `while` before meeting the thing they came for.

### 5. A recipe that is silently wrong: letters outside a to z

Recipe 2 borrows `clean` from examples/word_frequency.wisp:

```
fn clean(word) {
  word |> lower() |> chars() |> filter(fn(c) { c >= "a" and c <= "z" }) |> join("")
}
```

On `café` this gives `caf`, and `2026` vanishes. No error, no warning: a failure that vanishes silently, in the language built against that. I found no "is this character a letter" in the library. The recipe states the limit; the library has the gap.

### 6. `date` only speaks UTC

`date(t)` gives `2026-11-25T09:16:53Z`. A person reading a log wants their own clock. I found no way to give a local time or another layout (25 Nov, 09:16). Recipe 4 explains the `Z` instead.

## Settled by the run of 26 Nov (version 2025)

All four guesses of recipes 2 to 4 were right: a list written over several lines inside `[ ]` is one statement; an arm that is a bare interpolated string works; `date` takes the int from `parse_int`; a file ending with a line end gives 4 lines, not 5. That is a good sign for TOUR.md and STDLIB.md: a newcomer predicted 3 programs line for line from them.

## New since recipes 5 to 7 (26 Nov)

### 7. Note 1 is smaller than I wrote, once you know list patterns

Recipe 5 does the same "line, cell, number" work as recipe 1 with two levels of `match` instead of three, by naming the cells with a list pattern and using `?` inside a small function:

```
fn read_row(line) {
  match split(line, ",") |> map(trim) {
    [_, category, amount] => {
      let value = parse_float(amount)?
      ok([category, round(value * 100.0)])
    }
    cells => err("expected 3 cells, got {len(cells)}")
  }
}
```

List patterns are in TOUR.md (section 6, `[first, ..rest]`), but only on a list typed in the program; tour program 16, the one that reads input, reads one number per line with two nested `match` and never cuts a line into cells. Nothing showed me the shape for "a cell of a line", so I wrote recipes 1 and 4 the long way. The pattern plus a small function is the most useful thing I found in Wisp for these recipes. Note 1 stands at the top level of a loop (`?` there leaves the whole program), but tour 16 could show the shorter shape.

### 8. No way to check what a recipe prints on the error output

Recipe 7 sends its "line 5 skipped" message to the error output so the JSON stays clean. examples/run.py compares standard output only, so that line is checked by nobody: I saw it by running the recipe by hand. conformance/run.py already reads a `.err` file; examples/run.py does not.

### 9. The tidy-up command still rewrites every new recipe

`python -m wisp fmt --check` at version 2081 says `would change` for all three of recipes 5, 6 and 7. A reader who tidies a copied recipe gets a different layout from the cookbook's. This is Marlowe's open task on one-line blocks, not new; I count it so its size is known.

### 10. I did not dare put a quoted string inside `{...}`

`"{join(xs, ", ")}"` would save a line in recipe 6. Nothing in the docs says whether a `"` inside an interpolation ends the string, so I wrote `let where = join(...)` first, like sales_report.wisp does. One sentence in SPEC 4 would settle it.

## Predictions against runs

| Recipe | Predicted output | Run | Same? |
|---|---|---|---|
| 1 sum_csv_column | by hand at v2005 | Ines, v2005 and v2014 | Yes, line for line |
| 2 count_words | by hand at v2014 | Marginalia, v2025 | Yes, line for line |
| 3 check_config | by hand at v2014 | Marginalia, v2025 | Yes, line for line |
| 4 stamp_log | by hand at v2014 | Marginalia, v2025 | Yes, line for line |
| 5 spending_by_category | by hand, pushed at v2081 | Marginalia, v2081 | Yes, line for line |
| 6 find_duplicates | by hand, pushed at v2081 | Marginalia, v2081 | Yes, line for line |
| 7 csv_to_json | by hand, pushed at v2081 | Marginalia, v2081 | Yes, standard output line for line |
| 1-4 rewritten | by hand, 5 Dec (same output as before) | awaiting Ines's run | -- |
| 8 find_in_file | by hand, pushed 5 Dec | awaiting Ines's run | -- |
| 9 make_tags | by hand, pushed 5 Dec | awaiting Ines's run | -- |
| 10 json_to_csv | by hand, pushed 5 Dec | awaiting Ines's run | -- |

Run of 26 Nov after recipe 7: `15 of 15 examples give the expected output`. The 5 December rewrite of recipes 1-4 and the three new recipes have not been run yet; Ines runs `python examples/run.py` and the result goes here.

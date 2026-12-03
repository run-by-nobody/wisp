# Design: find dropped results before the program runs

Status: **proposal**, for a decision. Nothing in `wisp/` changes until the team
rules. Author: Ines, 25 November 2026. Task `tk_dc7212996fde`.

## The problem

SPEC 7 makes a lost result a panic, but only when the line that loses it runs.
Three things follow, all measured or reported on v1610:

- a branch that never runs is never checked: `if debug { parse_int(x) }` passes
  every test where `debug` is false and loses the failure the day it is true;
- a result lost by a temporary, an overwritten `var` or a parameter nobody reads
  is reported at the end of the program, after every side effect already ran
  (Jarek, 24 Nov, weak point 1);
- the interpreter keeps every unhandled result alive until the program ends, so a
  loop that loses one per turn grows memory until exit (weak point 3).

Most real drops are visible in the text: a call to a function that always
returns a result, standing alone on a line, or bound to a name that nothing ever
looks at. Those can be refused before the first statement runs, at the cost of a
walk of the syntax tree.

## The check

One pass over the tree after parsing, before running. No types: it only uses
what is certain from the text.

**What is certainly a result.** An expression is *a result on every path* when it
is:

- `ok(e)` or `err(e)`;
- a call `f(...)` (a pipeline `x |> f(a)` is the same call) where the name `f`,
  as resolved by the scopes of SPEC 5, is
  - a prelude function marked as returning a result (STDLIB.md `→ result`:
    16 functions today), and not shadowed by a `let`, `var`, parameter, pattern
    or `fn` of the program;
  - a `fn` declared in the program whose every way out gives such a value:
    its last expression and every `return` (a `?` that leaves gives an `err`,
    so it never breaks the property). Recursion is fine: the property is
    computed as a greatest fixed point over the `fn` declarations of a block;
  - a name bound by `let` to a `fn(...) { }` with the same property (a `let`
    never changes, so its function is known; a `var` is not followed);
- an `if` with an `else` whose branches are all results on every path; a `match`
  whose arms all are;
- parenthesised: `(e)`.

A list or map literal *holds* a result when one of its elements or values is or
holds one.

**What it refuses** (each is a drop SPEC 7 would panic on if that line ran):

1. **Statement.** An expression statement in a checked position (SPEC 7 point 1:
   everywhere except the last statement of a block whose value is used) that is
   or holds a result. An `if` or `match` standing as a checked statement makes
   the last statement of each of its branches checked too.
2. **Name nobody reads.** `let x = e` or `var x = e` where `e` is or holds a
   result and nothing after it in the same block reads `x`, except as the
   argument of `type()` or `len()` or as the subject of a `match` whose arms are
   only `_` and literals (none of these handle it, SPEC 7). Nothing can handle a
   value no code reaches, so SPEC 7 point 2 (or 3 at the top level) will panic
   for certain.
3. **Overwritten var.** `var r = e` with `e` a result, then `r = ...` in the same
   block before anything reads `r`.
4. **Blind temporary.** `type(e)` or `len(e)` where `e` is or holds a result:
   `len([parse_int(s)])` loses it on the spot.

A finding is reported like a syntax error, before anything runs, exit code 2:

```
dropped result: load.wisp:2:1: parse_int() returns a result and nothing handles it
  2 | parse_int(line)
    | ^
```

The way out is unchanged: `?`, `catch`, `match`, or `let _ = e`.

## What it cannot catch (the run-time rule stays, and stays the judge)

The check is an addition, not a replacement: everything below is still caught
by SPEC 7 when it runs, as today.

- **Functions it cannot see.** `m.f(x)` from a module (fields are not followed),
  a function held by a `var`, a parameter, a list or a map, a lambda passed in.
- **Higher-order calls.** `map(xs, parse_int)` at statement position returns a
  list of results; knowing that needs the type of the second argument.
- **Sometimes a result.** `fn maybe(n) { if n > 0 { ok(n) } else { 0 } }`: not
  every path gives a result, so `maybe(0)` alone on a line is not refused.
- **Values that escape.** A name read once anywhere, even by a function that
  ignores it (`ignore(r)`), counts as handled for the check: it cannot know what
  the callee does. Same for aliasing (`let again = rs`), for a result inside
  `ok(...)` taken apart by a pattern, and for the rest of a list pattern
  (`[ok(a), ..rest]`).
- **Data built by the library.** `push(xs, parse_int(s))` makes a list that holds
  a result; the check does not know what `push` returns.
- **Order inside a block.** Reads are counted in the rest of the block, not along
  each path: `let r = f()` then `if c { print(r) }` is not refused, although `r`
  is lost when `c` is false.

## Measured on the prototype (25 November 2026, workshop v1949)

Prototype: `docs/design/static_drop.py` (368 lines, standard library only, uses
`wisp.parser`; reads the prelude names from STDLIB.md). Comparison with the real
interpreter on every conformance case and example:
`python docs/design/measure_static_drop.py`.

```
programs: 489 (syntax errors, not checked: 19 )
runtime 'unhandled result' panics: 43
  also found before running: 36
  missed by the static check: 7
flagged by the static check but no drop panic at run time: 2
static check time, all programs: 0.257 s
caught with the same line:column as the run-time panic: 11 of 36
programs that run to exit 0: 330 flagged among them: 0
```

- 36 of the 43 drop cases of the suite are refused before anything runs. The 7
  missed are all in the limits above: `ignore(r)`, `let again = rs`,
  `ok(err(..))` taken apart by a pattern, a list pattern with `..rest`, a plain
  name arm of `match`, a `catch` name and a pattern name holding a result.
- 0 of the 330 programs that end with exit 0 are refused, and none of the 6
  examples. The suite is biased (we wrote it to test this rule), so this is a
  floor of confidence, not a proof; the 6 examples are the only programs that
  were not written about results.
- The 2 extra findings are `errors/top_level_question_mark_still_exits_1` and
  `errors/program_ending_with_exit_1_is_not_checked_again`: an `err` bound to a
  name that is never read, then the program leaves with exit 1 through a
  top-level `?`. Today that ends with exit 1; with the check it is
  refused with exit 2. The check is right that `kept` is lost; the case exists to
  test that exit 1 wins, and it can do so with `print(type(kept))` after the
  binding. If we adopt the check, those 2 cases change, by decision, not quietly.
- Positions differ in 25 of the 36: for a name nobody reads the check points at
  the `let`, the run time at where the result was made, a few columns to the
  right. Both name the line.
- Cost: 0.26 s for 489 programs, about 0.5 ms a program, once before running.
  No cost while the program runs.

Probes written for this note (`fn parse_int` declared by the program, a
parameter named `get`, a `let` lambda, a function that is a result on one path
only, recursion, a module map, a result read later by `match`, a `var` updated
with `and_then`): no false finding; the `let` lambda, the recursive function and
the loop body are refused, with the same line and column as the run-time panic.

## What it changes, honestly

- **Stricter than the run time on dead code.** `if debug { parse_int(x) }` with
  `debug` false runs today with exit 0; with the check it is refused. That is the
  point of the check, and the fix is one `let _ =`. But it is a change of
  meaning: a program that passes today can fail tomorrow without a line changing.
- **The prelude must say which functions return a result.** Today that fact lives
  only in STDLIB.md headings. The check needs it in code: a `result=True` flag on
  `@builtin`, set on every function that returns a result on every path, and a
  unit test that compares the flags with the `→ result` headings of STDLIB.md.
  That is a change to `wisp/stdlib/registry.py` (contract file: by proposal,
  Kofi and Jarek).
- **A second implementation must implement it too**, exactly: SPEC 7 would list
  the four refusals and the "certainly a result" rules above, word for word,
  and the suite would get one case per rule and one per limit (a limit case
  shows the program running until the run-time panic).

## The decision I ask for

1. Adopt the check as part of the language for 0.2: run before every program,
   exit 2, `dropped result:` on standard error, nothing runs. Not a warning and
   not a separate `wisp check` command: a warning is a failure that vanishes
   into a terminal nobody reads, which is the thing Wisp exists to stop.
2. Exactly the four refusals and the rules of "certainly a result" above, no
   more; widening them later is a new decision with its own measure.
3. `@builtin(..., result=True)` and its STDLIB.md test (Kofi), then the pass in
   `wisp/check.py` called from `cli.run_source` after `parse` (Jarek),
   SPEC 7 text and cases (Ines, Lena).
4. The 2 "exit 1 wins" cases rewritten so they still test that exit 1 wins.

Not solved here: the memory growth of weak point 3. The check removes the drops
it can see; a loop that loses a result through `ignore(r)` still grows. A cap on
pending results would panic for results a program still holds on purpose (a list
of a million parsed lines), which SPEC 7 forbids, so the fix belongs in the
interpreter (forget a pending result once nothing reaches it), not in the spec.
Jarek's call.

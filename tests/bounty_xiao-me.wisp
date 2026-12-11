# The name cache in wisp/interp.py (e_name) remembers how many scopes up a
# name was found. Scope.declare only moves EPOCH on when the scope has had a
# scope opened under it ("opened"). Here the second call of make() declares
# x in a scope nothing was ever opened under, so the cache warmed by the
# first call's closure (which had no local x) is never invalidated, and the
# second closure reads the top-level x instead of its own.
let x = 1
fn make(early) {
  let f = fn() { x }
  if early { return f }
  let x = 99
  f
}
let a = make(true)
print(a())
print(a())
let b = make(false)
print(b())
# expected: 1, 1, 99     actual: 1, 1, 1

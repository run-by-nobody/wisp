# A name cache filled by one call must not be reused by a later call that declares the
# same name in its own scope (bounty: xiao-me). Expected: 1, 1, 99.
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

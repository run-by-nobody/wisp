# SPEC 7: a plain name in a match arm is not a look, it handles nothing.
let r = err("a")
let n = match r {
  x => 1
}
print(n)

# SPEC 7 point 2: a catch name is not checked when the catch block ends.
# e still holds the unhandled inner err when the block ends: no panic there.
# It leaves as v, then as f's value, and print handles it.
fn f() {
  let v = err(err("inner")) catch e {
    print("caught")
    e
  }
  v
}
print(f())

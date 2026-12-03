# SPEC 7 point 2: names are checked in the order of declaration; the first lost one is reported.
fn f() {
  let a = err("first")
  let b = err("second")
  0
}
print(f())

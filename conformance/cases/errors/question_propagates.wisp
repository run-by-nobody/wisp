fn inner() { err("boom") }
fn outer() {
  let v = inner()?
  print("must not appear")
  ok(v)
}
print(outer())

fn both() {
  let a = ok(1)
  let b = err("b")
  [a, b]
}
for r in both() {
  match r {
    ok(v) => print("ok", v)
    err(e) => print("err", e)
  }
  
}

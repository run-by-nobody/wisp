fn f() {
  let r = ok(2)
  let v = r?
  ok(v + 1)
}
match f() {
  ok(v) => print("ok", v)
  err(e) => print("err", e)
}

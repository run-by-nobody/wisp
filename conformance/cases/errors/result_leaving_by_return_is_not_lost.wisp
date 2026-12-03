fn f(c) {
  let r = err("a")
  if c { return r }
  ok(0)
}
match f(true) {
  ok(v) => print("ok", v)
  err(e) => print("err", e)
}

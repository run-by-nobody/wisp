let r = err("a")
match r {
  ok(v) => print("ok", v)
  err(e) => print("err", e)
}
print("end")

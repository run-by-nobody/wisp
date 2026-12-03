let r = err("a")
match r {
  ok(v) => print(v)
  _ => print("not ok")
}

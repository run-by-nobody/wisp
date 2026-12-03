fn load(text) {
  let r = parse_int(text)
  r
}
match load("7") {
  ok(v) => print("ok", v)
  err(e) => print("err", e)
}

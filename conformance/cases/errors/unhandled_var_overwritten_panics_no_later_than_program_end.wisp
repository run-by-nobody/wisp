var r = err("first")
r = err("second")
let n = match r {
  ok(v) => 0
  err(e) => 1
}

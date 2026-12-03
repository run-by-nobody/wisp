fn show(r) {
  match r {
    ok(v) => "ok {v}"
    err(e) => "err {e}"
  }
}
print(show(ok(1)))
print(show(err("bad")))

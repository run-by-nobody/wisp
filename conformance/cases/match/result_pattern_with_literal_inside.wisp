fn f(r) {
  match r {
    ok(0) => "zero"
    ok(n) => "some"
    err(_) => "failed"
  }
}
print(f(ok(0)), f(ok(5)), f(err(1)))

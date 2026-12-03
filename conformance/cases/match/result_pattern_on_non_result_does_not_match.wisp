let x = match 5 {
  ok(v) => "ok"
  err(e) => "err"
  _ => "plain"
}
print(x)

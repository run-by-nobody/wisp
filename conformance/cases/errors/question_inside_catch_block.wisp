fn f() {
  let v = err("a") catch e { err("b: " + e)? }
  ok(v)
}
print(f())

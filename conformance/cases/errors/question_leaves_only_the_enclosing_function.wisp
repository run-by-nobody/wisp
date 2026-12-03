fn f() {
  let g = fn() {
    let v = err("inner")?
    ok(v)
  }
  let r = g()
  print("outer continued:", r)
}
f()

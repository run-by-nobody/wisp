# f leaves with err("second"), but r was never handled: exit 2, not a result
fn f() {
  let r = err("first")
  print("in f")
  let n = err("second")?
  ok(n)
}
print(f())
print("not reached")

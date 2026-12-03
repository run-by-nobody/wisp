let x = "outer"
fn show() { x }
fn caller() {
  let x = "inner"
  show()
}
print(caller())

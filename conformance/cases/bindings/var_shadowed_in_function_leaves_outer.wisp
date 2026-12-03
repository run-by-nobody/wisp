var x = 1
fn f() {
  var x = 10
  x = x + 1
  x
}
print(f())
print(x)

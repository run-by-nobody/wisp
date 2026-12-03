fn make_counter() {
  var n = 0
  fn() {
    n = n + 1
    n
  }
}
let a = make_counter()
let b = make_counter()
print(a())
print(a())
print(b())

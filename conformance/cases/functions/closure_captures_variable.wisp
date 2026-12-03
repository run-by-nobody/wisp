fn make_counter() {
  var n = 0
  fn() {
    n = n + 1
    n
  }
}
let c = make_counter()
print(c())
print(c())
print(c())

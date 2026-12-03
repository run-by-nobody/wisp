fn outer() {
  let r = helper(2)
  fn helper(x) { x * 3 }
  r
}
print(outer())

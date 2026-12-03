fn f() {
  let r = err("a")
  print("in f")
  return 1
}
print(f())
print("not reached")

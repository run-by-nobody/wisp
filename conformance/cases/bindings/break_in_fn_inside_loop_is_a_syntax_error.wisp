# a loop around the function does not count
print("must not appear")
for x in [1] {
  let f = fn() { break }
}

fn first_big(xs) {
  for x in xs {
    if x > 10 { return x }
  }
  nothing
}
print(first_big([1, 20, 30]))
print(first_big([1]))

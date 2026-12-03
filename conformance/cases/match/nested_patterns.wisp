let x = match ok([1, "two"]) {
  ok([n, "two"]) => n
  _ => 0
}
print(x)

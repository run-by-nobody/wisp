let x = match [1, 2, 3] {
  [head, ..rest] => rest
  _ => []
}
print(x)

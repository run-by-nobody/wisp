let x = match [1] {
  [a, b, ..rest] => "long"
  _ => "short"
}
print(x)

let x = match [1] {
  [head, ..rest] => rest
  _ => "no"
}
print(x)

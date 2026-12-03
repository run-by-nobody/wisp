# SPEC 6: a literal matches an equal value, and 1 == 1.0
let x = match 1.0 {
  1 => "one"
  _ => "other"
}
print(x)

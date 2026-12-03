# SPEC 4, ruling: an unescaped brace in a string pattern is a syntax error.
# Nothing runs: not even the first print.
print("never printed")
let x = 5
let r = match "5" {
  "{x}" => "interpolated"
  _ => "other"
}
print(r)

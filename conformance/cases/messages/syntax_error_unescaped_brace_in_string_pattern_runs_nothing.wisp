# SPEC 4 ruling: an unescaped brace in a string pattern is a syntax error, nothing runs.
print("never printed")
match "a" {
  "{" => print(1)
  _ => print(2)
}

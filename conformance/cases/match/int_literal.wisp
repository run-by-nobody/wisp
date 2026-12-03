fn name(n) {
  match n {
    1 => "one"
    2 => "two"
    _ => "many"
  }
}
print(name(1))
print(name(2))
print(name(9))

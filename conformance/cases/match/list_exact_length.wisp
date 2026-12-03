fn f(xs) {
  match xs {
    [] => "empty"
    [a] => "one {a}"
    [a, b] => "two {a} {b}"
    _ => "more"
  }
}
print(f([]))
print(f([1]))
print(f([1, 2]))
print(f([1, 2, 3]))

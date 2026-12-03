fn f(xs) {
  match xs {
    [0, ..rest] => "starts with zero"
    [_, "x"] => "ends with x"
    _ => "other"
  }
}
print(f([0, 5]))
print(f([1, "x"]))
print(f([1, 2]))

fn total(xs) {
  match xs {
    [] => 0
    [h, ..t] => h + total(t)
  }
}
print(total([1, 2, 3, 4]))

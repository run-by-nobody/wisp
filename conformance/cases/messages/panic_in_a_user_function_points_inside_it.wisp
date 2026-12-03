# SPEC 7: the position is the innermost failing expression, inside the function, not the call.
fn half(n) {
  n / 0
}
print(half(4))

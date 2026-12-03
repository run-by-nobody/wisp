# SPEC 6: s |> parse_int()? is parse_int(s)?
fn f(s) {
  let n = s |> parse_int()?
  ok(n + 1)
}
print(f("41"))
print(is_err(f("x")))

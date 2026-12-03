# SPEC 6: s |> parse_int? is parse_int(s)?
fn f(s) {
  let n = s |> parse_int?
  ok(n * 2)
}
print(f("21"))
print(is_err(f("x")))

fn f(s) {
  let n = s |> trim() |> parse_int()? |> abs()
  ok(n)
}
print(f(" -5 "))
print(f("x") catch e { "failed" })

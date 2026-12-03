print("a,b" |> split(",") |> map(upper) |> join("+"))
print({a: 1} |> put("b", 2) |> keys() |> len())

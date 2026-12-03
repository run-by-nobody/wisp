# SPEC 8
let xs = [1, 2, 3, 4]
print(xs |> filter(fn(x) { x % 2 == 0 }) |> map(fn(x) { x * 10 }) |> sum())

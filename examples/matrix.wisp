# Matrix multiplication. Shapes that do not fit are data, not a bug:
# multiply returns err and the caller has to look at it.
# Expected output: matrix.out

fn column(m, j) { map(m, fn(row) { row[j] }) }

fn dot(xs, ys) { zip(xs, ys) |> map(fn(p) { p[0] * p[1] }) |> sum() }

fn multiply(a, b) {
  if len(a[0]) != len(b) {
    return err("cannot multiply: {len(a[0])} columns by {len(b)} rows")
  }
  ok(map(a, fn(row) {
    map(range(len(b[0])), fn(j) { dot(row, column(b, j)) })
  }))
}

fn show(m) {
  for row in m {
    print(row |> map(fn(x) { pad_left(str(x), 5) }) |> join(""))
  }
}

let a = [[1, 2, 3], [4, 5, 6]]
let b = [[7, 8], [9, 10], [11, 12]]

match multiply(a, b) {
  ok(m) => show(m)
  err(e) => print(e)
}
match multiply(a, a) {
  ok(m) => show(m)
  err(e) => print(e)
}

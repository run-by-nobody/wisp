# Cookbook recipe 1: add up one column of a CSV file.
# Reads the file from standard input, skips the heading line, adds the third
# column. A line it cannot add is reported with its number, never counted as 0.
# Run: python -m wisp examples/cookbook/sum_csv_column.wisp < examples/cookbook/sum_csv_column.in
# Expected output: sum_csv_column.out

var total = 0.0
var counted = 0
var n = 0
var reading = true
while reading {
  match read_line() {
    ok(line) => {
      n = n + 1
      if n > 1 and trim(line) != "" {
        let cells = split(line, ",") |> map(trim)
        match get(cells, 2) {
          ok(cell) => {
            match parse_float(cell) {
              ok(amount) => {
                total = total + amount
                counted = counted + 1
              }
              err(reason) => { print("line {n} skipped: {reason}") }
            }
          }
          err(_) => { print("line {n} skipped: no third column") }
        }
      }
    }
    err(_) => { reading = false }
  }
}
let shown = fixed(total, 2)
print("{counted} rows added, total {shown}")
# Cookbook recipe 1: add up one column of a CSV file.
# Reads the file from standard input, skips the heading line, adds the third
# column. A line it cannot add is reported with its number, never counted as 0.
# Run: python -m wisp examples/cookbook/sum_csv_column.wisp < examples/cookbook/sum_csv_column.in
# Expected output: sum_csv_column.out

var total = 0.0
var counted = 0
var n = 0
for line in read_lines()? {
  n = n + 1
  if n == 1 or trim(line) == "" { continue }
  let cells = parse_csv_line(line) catch reason {
    print("line {n} skipped: {reason}")
    continue
  }
  let cell = get(cells, 2) catch _ {
    print("line {n} skipped: no third column")
    continue
  }
  let amount = parse_float(trim(cell)) catch reason {
    print("line {n} skipped: {reason}")
    continue
  }
  total = total + amount
  counted = counted + 1
}
let shown = fixed(total, 2)
print("{counted} rows added, total {shown}")

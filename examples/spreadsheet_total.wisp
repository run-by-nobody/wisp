# Adds up the amount column of a spreadsheet saved as CSV, names with commas
# and quotes included. A line it cannot read is reported, never counted as 0.
# Run: python -m wisp examples/spreadsheet_total.wisp < examples/spreadsheet_total.in
# Expected output: spreadsheet_total.out

var total = 0.0
var n = 0
for line in read_lines()? {
  n = n + 1
  if n == 1 or trim(line) == "" { continue }
  let cells = parse_csv_line(line) catch reason {
    print("line {n} skipped: {reason}")
    continue
  }
  match cells {
    [name, _, amount] => {
      let value = parse_float(amount) catch reason {
        print("line {n} skipped: {reason}")
        continue
      }
      total = total + value
      print(pad_right(name, 26) + pad_left(fixed(value, 2), 9))
    }
    _ => { print("line {n} skipped: expected 3 cells, got {len(cells)}") }
  }
}
print("total " + pad_left(fixed(total, 2), 29))

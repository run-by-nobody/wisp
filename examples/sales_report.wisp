# Reads sales lines "item,qty,unit price" from standard input and prints a
# table with totals. A bad line is reported with its number and skipped:
# it never turns into a silent zero in the total.
# Run: python -m wisp examples/sales_report.wisp < examples/sales_report.in
# Expected output: sales_report.out

fn parse_line(n, line) {
  match split(line, ",") |> map(trim) {
    [item, qty, price] => {
      let q = map_err(parse_int(qty), fn(e) { "line {n}: {e}" })?
      let p = map_err(parse_float(price), fn(e) { "line {n}: {e}" })?
      if q <= 0 { return err("line {n}: quantity must be positive: {q}") }
      ok({item: item, qty: q, price: p})
    }
    parts => err("line {n}: expected 3 fields, got {len(parts)}")
  }
}

var sales = []
var n = 0
var reading = true
while reading {
  match read_line() {
    ok(line) => {
      n = n + 1
      if trim(line) != "" and not starts_with(line, "#") {
        match parse_line(n, line) {
          ok(sale) => { sales = push(sales, sale) }
          err(reason) => { print("skipped {reason}") }
        }
      }
    }
    err(_) => { reading = false }
  }
}

fn money(cents) {
  let pennies = pad_left(str(cents % 100), 2, "0")
  "{thousands(cents / 100)}.{pennies}"
}

var rows = [["item", "qty", "unit", "total"]]
var cents = 0
for s in sales {
  let line_cents = round(s.price * 100.0) * s.qty
  cents = cents + line_cents
  rows = push(rows, [s.item, s.qty, fixed(s.price, 2), money(line_cents)])
}
print()
print(table(rows, "lrrr"))
print()
let units = fold(sales, 0, fn(a, s) { a + s.qty })
print("{len(sales)} lines, {thousands(units)} units, total {money(cents)}")

# Cookbook recipe 5: total the spending of each category of a CSV file,
# biggest first, with the share of each in the whole.
# Run: python -m wisp examples/cookbook/spending_by_category.wisp < examples/cookbook/spending_by_category.in
# Expected output: spending_by_category.out

# One line "date,category,amount" gives ok([category, cents]) or err(reason).
# Money is kept in whole cents, so 0.1 + 0.2 never drifts.
fn read_row(line) {
  match split(line, ",") |> map(trim) {
    [_, category, amount] => {
      let value = parse_float(amount)?
      ok([category, round(value * 100.0)])
    }
    cells => err("expected 3 cells, got {len(cells)}")
  }
}

fn money(cents) {
  let pennies = pad_left(str(cents % 100), 2, "0")
  "{cents / 100}.{pennies}"
}

var cents_by_category = {}
var added = 0
var n = 0
var reading = true
while reading {
  match read_line() {
    ok(line) => {
      n = n + 1
      if n > 1 and trim(line) != "" {
        match read_row(line) {
          ok([category, cents]) => {
            cents_by_category = update(cents_by_category, category, 0, fn(c) { c + cents })
            added = added + 1
          }
          err(reason) => { print("line {n} skipped: {reason}") }
        }
      }
    }
    err(_) => { reading = false }
  }
}

let total = sum(values(cents_by_category))

# Biggest first; two categories with the same total come in alphabetical order.
let ranked = entries(cents_by_category)
  |> sort_by(fn(e) { e[0] })
  |> sort_by(fn(e) { 0 - e[1] })

var rows = [["category", "spent", "share"]]
for e in ranked {
  let share = fixed(float(e[1]) * 100.0 / float(total), 1)
  rows = push(rows, [e[0], money(e[1]), "{share}%"])
}

print()
print(table(rows, "lrr"))
print()
print("{added} rows, total {money(total)}")

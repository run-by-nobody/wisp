# Cookbook recipe 7: turn a CSV file with a heading line into JSON, one
# object per row, named by the heading. Rows of the wrong length are told
# on the error output, so the JSON printed stays clean.
# Run: python -m wisp examples/cookbook/csv_to_json.wisp < examples/cookbook/csv_to_json.in > contacts.json
# Expected output: csv_to_json.out (standard output only)

fn cells_of(line) {
  split(line, ",") |> map(trim)
}

# ["name", "city"] and ["Ada", "London"] give {name: "Ada", city: "London"}.
fn row_to_map(header, cells) {
  fold(zip(header, cells), {}, fn(m, pair) { put(m, pair[0], pair[1]) })
}

let header = match read_line() {
  ok(line) => cells_of(line)
  err(_) => []
}

var rows = []
var n = 1
var reading = true
while reading {
  match read_line() {
    ok(line) => {
      n = n + 1
      let cells = cells_of(line)
      if len(cells) == len(header) {
        rows = push(rows, row_to_map(header, cells))
      } else if trim(line) != "" {
        eprint("line {n} skipped: {len(cells)} cells, the heading has {len(header)}")
      }
    }
    err(_) => { reading = false }
  }
}

print(to_json(rows, 2))

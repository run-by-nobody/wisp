# Cookbook recipe 6: find the addresses written more than once in a list,
# even when the capitals or the spaces differ, and print the clean list.
# Run: python -m wisp examples/cookbook/find_duplicates.wisp < examples/cookbook/find_duplicates.in
# Expected output: find_duplicates.out

# For each address (in lower case, spaces cut off): the lines it is on.
# A map keeps its keys in the order they first came, so the clean list
# keeps the order of the file.
var lines_of = {}
var filled = 0
var n = 0
var reading = true
while reading {
  match read_line() {
    ok(line) => {
      n = n + 1
      let address = line |> trim() |> lower()
      if address != "" {
        filled = filled + 1
        lines_of = update(lines_of, address, [], fn(ns) { push(ns, n) })
      }
    }
    err(_) => { reading = false }
  }
}

let repeated = entries(lines_of) |> filter(fn(e) { len(e[1]) > 1 })
for e in repeated {
  let where = join(map(e[1], str), ", ")
  print("{e[0]} is on lines {where}")
}
print("{len(lines_of)} different addresses on {filled} lines, {len(repeated)} written more than once")
print()
print("clean list:")
for address in keys(lines_of) {
  print(address)
}

# Keeps a small inventory in a JSON file: saves it, logs each change to a
# second file, reads both back. Every file operation returns a result, and
# each one is handled: with ?, with catch, or by printing it.
# Run it in an empty folder: it writes inventory.json, changes.log, broken.json.
# Expected output: inventory_files.out

fn load(path) {
  let text = read_file(path)?
  parse_json(text)
}

fn change(stock, item, delta) {
  let have = get(stock, item) catch e { 0 }
  if have + delta < 0 { return err("only {have} {item} left, cannot take {0 - delta}") }
  append_file("changes.log", "{item} {delta}\n")?
  ok(put(stock, item, have + delta))
}

print("before:", exists("inventory.json"))
let first = load("inventory.json") catch reason {
  print("starting empty:", reason)
  {}
}

var stock = first
for step in [["bolts", 200], ["nuts", 150], ["bolts", -30], ["nuts", -400], ["washers", 75]] {
  stock = change(stock, step[0], step[1]) catch reason {
    print("refused:", reason)
    stock
  }
}
write_file("inventory.json", to_json(stock, 2))?

print("after:", exists("inventory.json"), list_dir("."))
let again = load("inventory.json")?
print("same as saved:", again == stock)
print(table(entries(again)))
print("log:", lines(read_file("changes.log")?))

write_file("broken.json", "\{\"bolts\": 170,\n \"nuts\" 150\}")?
print(load("broken.json"))

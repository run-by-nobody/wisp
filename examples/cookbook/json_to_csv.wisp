# Cookbook recipe 10: turn a JSON list of records into a spreadsheet (CSV).
# The reverse of recipe 7. Reads a JSON array of objects from standard input;
# the columns are the keys of the first record, in their order.
# Run: python -m wisp examples/cookbook/json_to_csv.wisp < examples/cookbook/json_to_csv.in
# Expected output: json_to_csv.out

# The column names: the keys of the first record, or none for an empty list.
fn header_of(rows) {
  match first(rows) {
    ok(row) => keys(row)
    err(_) => []
  }
}

# The value of one column of one record, as text; "" when the record lacks it.
fn cell(row, name) {
  match get(row, name) {
    ok(value) => str(value)
    err(_) => ""
  }
}

match parse_json(read_input()?) {
  err(reason) => print("not valid JSON: {reason}")
  ok(data) => {
    let header = header_of(data)
    print(join(header, ","))
    for row in data {
      let cells = map(header, fn(name) { cell(row, name) })
      print(join(cells, ","))
    }
  }
}

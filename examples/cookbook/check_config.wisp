# Cookbook recipe 3: check a JSON settings file before a program uses it.
# Says which settings are missing or of the wrong kind, and how many are fine.
# Run: python -m wisp examples/cookbook/check_config.wisp < examples/cookbook/check_config.in
# Expected output: check_config.out

# The answer for one setting: "ok", or a sentence saying what is wrong.
fn check(config, name, wanted) {
  match get(config, name) {
    err(_) => "{name}: missing"
    ok(value) => {
      let found = type(value)
      if found == wanted { "ok" } else { "{name}: should be {wanted}, is {found}" }
    }
  }
}

# Read the whole file, line by line, and put the lines back together.
var text_lines = []
var reading = true
while reading {
  match read_line() {
    ok(line) => { text_lines = push(text_lines, line) }
    err(_) => { reading = false }
  }
}

let wanted = [
  ["site", "str"],
  ["port", "int"],
  ["open_days", "list"],
  ["email", "str"],
  ["phone", "str"]
]

match parse_json(join(text_lines, "\n")) {
  err(reason) => print("not valid JSON: {reason}")
  ok(config) => {
    if type(config) != "map" {
      print("the file must be one object, written between braces")
    } else {
      var bad = 0
      for pair in wanted {
        let verdict = check(config, pair[0], pair[1])
        if verdict != "ok" {
          bad = bad + 1
          print(verdict)
        }
      }
      print("{len(wanted) - bad} of {len(wanted)} settings are fine")
    }
  }
}

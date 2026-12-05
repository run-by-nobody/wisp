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

let wanted = [
  ["site", "str"],
  ["port", "int"],
  ["open_days", "list"],
  ["email", "str"],
  ["phone", "str"]
]

# read_input() gives all of standard input as one text, ready for parse_json.
match parse_json(read_input()?) {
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

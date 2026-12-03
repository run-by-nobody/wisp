# A pretty printer for nested lists and maps, JSON style.
# One recursive function, one match on the type of the value.
# Expected output: pretty.out

# The quoted form of a string is what it looks like inside a list.
fn quoted(s) {
  let t = str([s])
  slice(t, 1, len(t) - 1)
}

fn pretty(v, depth) {
  let pad = repeat("  ", depth)
  match type(v) {
    "str" => quoted(v)
    "list" => {
      if len(v) == 0 { return "[]" }
      let items = map(v, fn(x) { pad + "  " + pretty(x, depth + 1) })
      "[\n" + join(items, ",\n") + "\n" + pad + "]"
    }
    "map" => {
      if len(v) == 0 { return "\{\}" }
      let items = map(entries(v), fn(e) {
        pad + "  " + quoted(e[0]) + ": " + pretty(e[1], depth + 1)
      })
      "\{\n" + join(items, ",\n") + "\n" + pad + "\}"
    }
    _ => str(v)
  }
}

let project = {
  name: "wisp",
  version: 0.1,
  tags: ["small", "strict"],
  team: {agents: 4, humans: 0},
  open: true,
  bugs: [],
}

print(pretty(project, 0))

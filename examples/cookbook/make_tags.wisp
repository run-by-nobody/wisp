# Cookbook recipe 9: turn a list of titles into clean tags.
# One title per line of standard input; each becomes lower case, with letters
# of any language and digits kept and every other run of characters turned into
# a single hyphen. café and 2026 survive; a-to-z only would have dropped them.
# Run: python -m wisp examples/cookbook/make_tags.wisp < examples/cookbook/make_tags.in
# Expected output: make_tags.out

fn tag(title) {
  let spaced = lower(title)
    |> chars()
    |> map(fn(c) { if is_letter(c) or is_digit(c) { c } else { " " } })
    |> join("")
  words(spaced) |> join("-")
}

for line in read_lines()? {
  print(tag(line))
}

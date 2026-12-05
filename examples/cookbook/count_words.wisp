# Cookbook recipe 2: count the lines and words of a text, and name the three
# words used most. Capital letters and punctuation do not make a new word;
# letters of any language and digits are kept, so café and 2026 count.
# Run: python -m wisp examples/cookbook/count_words.wisp < examples/cookbook/count_words.in
# Expected output: count_words.out

fn keep(c) { is_letter(c) or is_digit(c) }

fn clean(word) {
  lower(word) |> chars() |> filter(keep) |> join("")
}

var line_count = 0
var word_count = 0
var counts = {}
for line in read_lines()? {
  line_count = line_count + 1
  let found = words(line) |> map(clean) |> filter(fn(x) { len(x) > 0 })
  word_count = word_count + len(found)
  for w in found {
    counts = update(counts, w, 0, fn(k) { k + 1 })
  }
}

print("{line_count} lines, {word_count} words, {len(counts)} different")

# sort_by keeps equal things in their order: first by word, then by count,
# largest first. Words used equally often come out in alphabetical order.
let ranked = entries(counts)
  |> sort_by(fn(e) { e[0] })
  |> sort_by(fn(e) { 0 - e[1] })

for e in slice(ranked, 0, 3) {
  print("{e[1]} x {e[0]}")
}

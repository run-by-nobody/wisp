# Word frequency: the most used words of a text, as a bar chart.
# One pipeline from raw text to a map of counts; `update` is the counter idiom.
# is_letter keeps "café" whole and is_digit keeps "2026": a to z would not.
# Expected output: word_frequency.out

let text = "the cat saw the dog. The dog saw the bird, and the bird saw the cat! Café owners saw the café in 2026."

fn clean(word) {
  word
    |> lower()
    |> chars()
    |> filter(fn(c) { is_letter(c) or is_digit(c) })
    |> join("")
}

let counts = text
  |> words()
  |> map(clean)
  |> filter(fn(w) { len(w) > 0 })
  |> fold({}, fn(acc, w) { update(acc, w, 0, fn(n) { n + 1 }) })

# sort_by is stable: order by word first, then by count, largest first.
let ranked = entries(counts)
  |> sort_by(fn(e) { e[0] })
  |> sort_by(fn(e) { 0 - e[1] })

for e in slice(ranked, 0, 5) {
  let bar = repeat("#", e[1])
  print(pad_right(e[0], 6) + bar + " {e[1]}")
}
print("{len(counts)} different words")

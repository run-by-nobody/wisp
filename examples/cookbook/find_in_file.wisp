# Cookbook recipe 8: show only the lines that contain a word.
# Reads a file from standard input and prints the matching lines with their
# number. Upper and lower case are treated the same.
# Run: python -m wisp examples/cookbook/find_in_file.wisp < examples/cookbook/find_in_file.in
# Expected output: find_in_file.out

# Change this to the word you are looking for.
let needle = "error"

var n = 0
var shown = 0
for line in read_lines()? {
  n = n + 1
  if contains(lower(line), lower(needle)) {
    shown = shown + 1
    print("{n}: {line}")
  }
}
print("{shown} of {n} lines contain {needle}")

# Cookbook recipe 4: a dated log line. Each line of the log starts with a
# moment written as seconds since 1970; print it as a date a person can read.
# A line that does not start with a number is reported, not guessed.
# Run: python -m wisp examples/cookbook/stamp_log.wisp < examples/cookbook/stamp_log.in
# Expected output: stamp_log.out

var n = 0
for line in read_lines()? {
  n = n + 1
  let parts = words(line)
  if parts == [] {
    print("line {n} skipped: empty")
    continue
  }
  let seconds = parse_int(parts[0]) catch reason {
    print("line {n} skipped: {reason}")
    continue
  }
  let what = join(slice(parts, 1), " ")
  print("{date(seconds)}  {what}")
}

# Cookbook recipe 4: a dated log line. Each line of the log starts with a
# moment written as seconds since 1970; print it as a date a person can read.
# A line that does not start with a number is reported, not guessed.
# Run: python -m wisp examples/cookbook/stamp_log.wisp < examples/cookbook/stamp_log.in
# Expected output: stamp_log.out

var n = 0
var reading = true
while reading {
  match read_line() {
    ok(line) => {
      n = n + 1
      match words(line) {
        [] => { print("line {n} skipped: empty") }
        [stamp, ..rest] => {
          match parse_int(stamp) {
            ok(seconds) => {
              let when = date(seconds)
              let what = join(rest, " ")
              print("{when}  {what}")
            }
            err(reason) => { print("line {n} skipped: {reason}") }
          }
        }
      }
    }
    err(_) => { reading = false }
  }
}

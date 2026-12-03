# Helper module of messages/panic_in_module_gives_the_module_file_and_position (not a case).
fn explode(n) {
  let m = n + 1
  m / 0
}

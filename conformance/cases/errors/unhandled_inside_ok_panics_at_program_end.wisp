# the outer result is handled by match, the one inside is bound by a
# pattern name and never handled
match ok(err("inner")) {
  ok(v) => print("outer handled")
  err(e) => print("no")
}

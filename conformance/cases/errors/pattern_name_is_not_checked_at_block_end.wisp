# SPEC 7 point 2: a name bound by a pattern is not checked when the arm block ends.
# x still holds the unhandled inner err when the arm ends: no panic there.
# It leaves as n, then as f's value, and print handles it.
fn f() {
  let n = match ok(err("inner")) {
    ok(x) => {
      print("matched")
      x
    }
    err(e) => err("other")
  }
  n
}
print(f())

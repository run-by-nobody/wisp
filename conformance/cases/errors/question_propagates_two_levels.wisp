fn a() { err("deep") }
fn b() { ok(a()? + 1) }
fn c() { ok(b()? + 1) }
print(c())

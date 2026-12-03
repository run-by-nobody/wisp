fn half(n) { if n % 2 == 0 { ok(n / 2) } else { err("odd: {n}") } }
print(and_then(ok(8), half))
print(and_then(ok(3), half))
print(and_then(err("early"), half))

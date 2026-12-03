# SPEC 7: and_then handles its argument; the result it returns is a new, unhandled one.
let r = and_then(ok(2), fn(n) { ok(n + 1) })
print("made")

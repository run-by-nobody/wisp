# SPEC 7: == handles every result INSIDE both operands, not only at the top.
let xs = [err("a"), ok(1)]
print(xs == [err("a"), ok(1)])

# SPEC 8 decision: put(xs, i, v) out of range is a panic, reported at the name put.
let xs = [1, 2, 3]
let ys = put(xs, 1, 9)
print(ys)
let zs = put(ys, 7, 0)

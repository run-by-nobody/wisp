# SPEC 8: fold(xs, start, f) calls f(acc, x)
print(fold(["a", "b", "c"], "", fn(acc, x) { acc + x }))
print(fold([1, 2, 3], 10, fn(acc, x) { acc - x }))

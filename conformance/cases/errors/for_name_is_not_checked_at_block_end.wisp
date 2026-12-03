let rs = [ok(1), ok(2)]
var n = 0
for r in rs { n = n + 1 }
print(n)
for r in rs { print(unwrap_or(r, 0)) }

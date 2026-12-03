# showing a failure is handling it: it has not vanished
let r = err("a")
print(r)
let rs = [ok(1), err("b")]
print(rs)

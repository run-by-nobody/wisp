let v = if true { err("b") } else { ok(1) }
catch e { e + "2" }
print(v)

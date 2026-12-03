let v = err("a") catch e { err("b") } catch e2 { e2 + "!" }
print(v)

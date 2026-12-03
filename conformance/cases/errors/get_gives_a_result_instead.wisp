let m = {a: 1}
print(get(m, "a"))
print(is_err(get(m, "b")))
print(get(m, "b") catch e { "absent" })

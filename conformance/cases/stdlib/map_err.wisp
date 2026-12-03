let shout = fn(e) { e + "!" }
print(map_err(err("x"), shout))
print(map_err(ok(1), shout))

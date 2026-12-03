let inc = fn(x) { x + 1 }
print(map_ok(ok(1), inc))
print(map_ok(err("x"), inc))

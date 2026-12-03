fn twice(f, x) { f(f(x)) }
print(twice(fn(x) { x + 3 }, 1))

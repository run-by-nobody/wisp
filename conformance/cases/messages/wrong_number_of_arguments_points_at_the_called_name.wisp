# SPEC 7: calling a fn with too many arguments is a panic, at the name of the function called.
fn twice(x) { x * 2 }
print(twice(2))
print(1 + twice(2, 3))

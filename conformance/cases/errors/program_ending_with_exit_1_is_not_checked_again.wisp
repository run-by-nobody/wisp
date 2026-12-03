# SPEC 7 point 3: a program that ends with exit code 1 is not checked again.
let lost = err("never handled")
print("a")
let n = parse_int("4x")?

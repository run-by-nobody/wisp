# SPEC 7: ? on an err at the top level prints "error: " and the text of the reason, exit 1.
print("a")
let n = parse_int("4x")?
print("never")

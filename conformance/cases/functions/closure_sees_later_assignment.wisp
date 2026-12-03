# SPEC 5: the variable, not a copy
var x = 1
let f = fn() { x }
x = 2
print(f())

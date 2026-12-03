# SPEC 7 item 4: print handles the results it writes, not those a string was made from.
let r = err("x")
let s = "r is {r}"
print(s)
print("end")

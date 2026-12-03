# SPEC 7 item 4 (ruling of 25 Nov): str(r) and "{r}" make a string and leave r unhandled.
# Only print handles what it shows. r is the oldest lost result: the program end reports it.
let r = ok(1)
let q = err("x")
print("got {r}")
print(len(str(q)))

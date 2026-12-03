# SPEC 7: map_err handles its argument; the result it returns is a new, unhandled one.
let r = map_err(err("a"), fn(e) { e + "!" })
print("made")

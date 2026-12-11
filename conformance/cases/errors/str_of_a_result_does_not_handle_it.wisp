# FAILING until tk_0d633e5f64b1 lands: SPEC 7 puts an unhandled result at its statement (3:1), the run gives the call inside it (3:13).
# SPEC 7 item 4 (ruling of 25 Nov): str(r) makes a string and does not handle r. This is the shape that would silence it.
let s = str(parse_int("x"))
print("made the string")
print(len(s) > 0)

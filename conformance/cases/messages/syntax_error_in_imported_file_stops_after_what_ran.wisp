# FAILING until tk_0d633e5f64b1 lands: the run prints "panic: ... cannot import", not the "syntax error: <path>:3:16:" line SPEC 9 and 7 name.
# SPEC 9 and 7: a syntax error in an imported file is reported when the import runs; what the program printed before stays printed, exit 2.
print("before the import")
import "lib/bad_syntax" as bad
print("never printed")

# SPEC 9: top-level vars are never exported.
import "lib/counter" as c
print(c.kept)
print(c.hidden_var)

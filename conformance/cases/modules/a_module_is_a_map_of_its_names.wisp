# SPEC 9: name is bound to a map of the top-level let and fn names; fields are names.
import "lib/counter" as c
print(type(c))
print(c.next(c.start))
print(c.kept)

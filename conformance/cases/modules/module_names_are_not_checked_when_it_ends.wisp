# SPEC 7 point 2: the top-level names of an imported file leave with the module.
# lib/counter binds kept = err("kept"); it is handled here by print, so nothing panics.
import "lib/counter" as c
print("imported")
print(c.kept)

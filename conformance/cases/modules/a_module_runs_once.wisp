# SPEC 9: a second import of the same file reuses the first run.
import "lib/counter" as a
import "lib/counter" as b
print(a.start + b.start)
print(b.kept)

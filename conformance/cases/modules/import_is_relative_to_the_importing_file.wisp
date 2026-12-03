# SPEC 9: a path is relative to the importing file, not to the current folder.
import "lib/uses_counter" as u
print(u.value)

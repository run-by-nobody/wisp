# SPEC 7 and 9: a missing imported file is a panic at the import, named relative to the
# main file, never by a path of the machine.
print("before")
import "lib/no_such_shapes" as s

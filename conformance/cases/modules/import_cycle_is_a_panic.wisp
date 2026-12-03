# SPEC 9: import cycles are a panic.
import "lib/cycle_a" as a
print("never")

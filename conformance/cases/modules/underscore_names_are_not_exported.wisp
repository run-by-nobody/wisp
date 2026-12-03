# SPEC 9: names starting with _ are not in the map.
import "lib/counter" as c
print(c.kept)
print(c._private)

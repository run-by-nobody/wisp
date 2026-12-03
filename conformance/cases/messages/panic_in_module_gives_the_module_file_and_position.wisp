# SPEC 7 and 9: a panic inside an imported file gives the position in that file.
import "lib/boom" as boom
print("imported")
print(boom.explode(3))

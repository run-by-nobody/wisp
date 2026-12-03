# Helper of modules/import_is_relative_to_the_importing_file (not a case).
import "counter" as c
print(c.kept)
let value = c.next(c.start)

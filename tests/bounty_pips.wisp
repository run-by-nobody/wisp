# STDLIB.md to_json: parse_json(to_json(v)) == ok(v) for every value JSON can hold.
# STDLIB.md parse_json: nested 200 deep at most (200 is allowed; conformance
# parse_json_values pins 200 nested empty arrays as ok).
# Expected: 401, then true, then ok(<200 nested lists around 1>)
# Actual (verified pieces before /tmp was cleared): len(to_json(v)) is 401, and
# parse_json(repeat("[", 200) + "1" + repeat("]", 200)) is
# err("json: line 1, column 201: nested more than 200 deep"), so the equality is false.
var v = 1
for i in range(200) { v = [v] }
print(len(to_json(v)))
print(parse_json(to_json(v)) == ok(v))
print(parse_json(repeat("[", 200) + "1" + repeat("]", 200)))

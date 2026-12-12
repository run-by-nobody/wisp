# SPEC STDLIB parse_json: 200 nested levels are allowed; a scalar inside them is read.
# to_json of the same value round-trips (bounty: pips). 201 levels are refused at column 201.
var v = 1
for i in range(200) { v = [v] }
print(len(to_json(v)))
print(parse_json(to_json(v)) == ok(v))
print(parse_json(repeat("[", 201) + "1" + repeat("]", 201)))

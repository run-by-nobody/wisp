# Floats keep their dot, so parse_json(to_json(v)) == ok(v)
let v = {a: [1, 2.0, "é", nothing], b: true}
print(to_json(v))
print(parse_json(to_json(v)) == ok(v))
print(to_json(["a\"b\n\t"]))

# null is nothing, a number without . or exponent is an int of any size, keys keep the order of the text
print(parse_json("\{\"b\": 1, \"a\": [123456789012345678901234567890, 1e2, -0.5, \"x\", false, null]\}"))
print(parse_json(" \t\n[]\n"))
print(is_ok(parse_json(repeat("[", 200) + repeat("]", 200))))

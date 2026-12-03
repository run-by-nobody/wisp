let rs = map(["1", "x", "3"], parse_int)
for r in rs { print(unwrap_or(r, 0)) }

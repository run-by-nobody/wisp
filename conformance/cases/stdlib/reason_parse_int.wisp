print(parse_int("4x") catch e { e })
print(parse_int(" 4") catch e { "strict" })
print(parse_int("1_000") catch e { "strict" })

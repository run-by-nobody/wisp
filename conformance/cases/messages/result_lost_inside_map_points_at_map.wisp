# SPEC 7 (ruling of 25 Nov): a result made inside a library call was made at that call.
# parse_int runs inside map; the lost ok(1) is reported at map.
let xs = ["1"] |> map(parse_int)
print(len(xs))

# exit code 1 wins: the program did not end normally, point 3 does not apply
let kept = err("never handled")
print("before")
let n = parse_int("x")?

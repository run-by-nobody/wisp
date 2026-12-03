# SPEC 7: x |> f() is a call of f; a panic in it is reported at the name f.
let n = 5
print("ok")
n |> str() |> len() |> len()

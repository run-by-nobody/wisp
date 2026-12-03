# SPEC 7 point 2: a block ending by continue checks its let names.
for i in [1, 2] {
  let r = err("lost {i}")
  print(i)
  continue
}
print("after")

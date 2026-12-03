# a let name answers for what it holds, even when an outer name holds it too
let rs = [err("a")]
if true {
  let again = rs
  print("inner")
}
print("not reached")

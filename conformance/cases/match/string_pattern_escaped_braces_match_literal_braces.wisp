# SPEC 4, ruling: \{ and \} in a pattern are the characters { and }
let x = 5
let r = match "\{x\}" {
  "\{x\}" => "literal braces"
  _ => "other"
}
print(r)
let s = match "{x}" {
  "\{x\}" => "literal braces"
  "5" => "the text of x"
  _ => "other"
}
print(s)

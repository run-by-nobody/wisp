# SPEC 7, the example, word for word
fn parse_port(text) {
  let n = parse_int(text)?            # err? leave parse_port with that err
  if n < 1 or n > 65535 { return err("port out of range: {n}") }
  ok(n)
}

let port = parse_port("80a") catch e { 8080 }     # replace the failure
print(port)
match parse_port("70000") {
  ok(p)  => print("port", p)
  err(e) => print("bad:", e)
}

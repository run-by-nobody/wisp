let rs = [ok(1), err("b")]
match rs {
  [ok(a), ..rest] => print(a)
  _ => print("other")
}

fn f(v) {
  match v {
    true => "t"
    false => "f"
    nothing => "n"
    _ => "other"
  }
}
print(f(true), f(false), f(nothing), f(0))

# count does not handle xs and does not have to: the caller still answers for it
fn count(xs) { len(xs) }
let rs = [ok(1)]
print(count(rs))
for r in rs { print(unwrap_or(r, 0)) }

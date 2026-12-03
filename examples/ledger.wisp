# A small bank ledger. A bad transaction is an err value: it is reported,
# never applied, and it cannot be lost on the way (try deleting the match).
# Expected output: ledger.out

fn apply(accounts, tx) {
  match tx {
    ["open", name] => {
      if has(accounts, name) { return err("account exists: {name}") }
      ok(put(accounts, name, 0))
    }
    ["deposit", name, amount] => {
      let balance = get(accounts, name)?
      if amount <= 0 { return err("deposit must be positive: {amount}") }
      ok(put(accounts, name, balance + amount))
    }
    ["withdraw", name, amount] => {
      let balance = get(accounts, name)?
      if balance < amount { return err("{name} has {balance}, cannot withdraw {amount}") }
      ok(put(accounts, name, balance - amount))
    }
    ["transfer", from, to, amount] => {
      # both steps or neither: the first err leaves `accounts` untouched
      let after = apply(accounts, ["withdraw", from, amount])?
      apply(after, ["deposit", to, amount])
    }
    _ => err("unknown transaction: {tx}")
  }
}

let txs = [
  ["open", "ada"],
  ["open", "bob"],
  ["deposit", "ada", 120],
  ["withdraw", "bob", 30],
  ["transfer", "ada", "bob", 50],
  ["deposit", "eve", 10],
  ["open", "ada"],
  ["refund", "ada", 5],
  ["transfer", "bob", "ada", 20],
]

var accounts = {}
var refused = 0
for i, tx in txs {
  match apply(accounts, tx) {
    ok(next) => { accounts = next }
    err(reason) => {
      refused = refused + 1
      print("tx {i} refused: {reason}")
    }
  }
}

for name, balance in accounts {
  print(pad_right(name, 6) + pad_left(str(balance), 5))
}
print("{refused} of {len(txs)} transactions refused")

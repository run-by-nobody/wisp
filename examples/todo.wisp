# A to-do list as a reducer: reduce(state, action) gives the next state or an
# err. The state never changes in place, so a refused action costs nothing.
# Expected output: todo.out

fn reduce(state, action) {
  match action {
    ["add", title] => {
      let top = max_of(map(state, fn(t) { t.id })) catch e { 0 }
      ok(push(state, {id: top + 1, title: title, done: false}))
    }
    ["done", id] => {
      let ids = map(state, fn(t) { t.id })
      let i = map_err(index_of(ids, id), fn(e) { "no task {id}" })?
      ok(put(state, i, put(state[i], "done", true)))
    }
    ["remove", id] => {
      let kept = filter(state, fn(t) { t.id != id })
      if len(kept) == len(state) { return err("no task {id}") }
      ok(kept)
    }
    _ => err("unknown action: {action}")
  }
}

let actions = [
  ["add", "write the spec"],
  ["add", "build the interpreter"],
  ["add", "ship"],
  ["done", 1],
  ["done", 7],
  ["remove", 2],
  ["add", "celebrate"],
  ["archive", 1],
]

var state = []
for action in actions {
  state = reduce(state, action) catch reason {
    print("skipped: {reason}")
    state
  }
}

for t in state {
  let mark = if t.done { "x" } else { " " }
  print("[{mark}] {t.id} {t.title}")
}

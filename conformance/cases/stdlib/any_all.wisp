print(any([1, 2], fn(x) { x > 1 }), any([1, 2], fn(x) { x > 5 }))
print(all([1, 2], fn(x) { x > 0 }), all([1, 2], fn(x) { x > 1 }))

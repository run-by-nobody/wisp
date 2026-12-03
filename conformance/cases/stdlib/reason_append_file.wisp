print(append_file("conformance/cases", "x") catch e { e })
print(append_file("conformance/cases/stdlib/no_such_dir/log.txt", "x") catch e { e })

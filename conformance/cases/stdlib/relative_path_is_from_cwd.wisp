# A path starts at the folder you run wisp in, not the folder this program sits in.
# Run from the project root, the "wisp" package folder is found; this program file sits
# next to this case in conformance/cases/stdlib/, but a path is not looked up there, so
# its own name is not found.
print(exists("wisp"))
print(exists("relative_path_is_from_cwd.wisp"))

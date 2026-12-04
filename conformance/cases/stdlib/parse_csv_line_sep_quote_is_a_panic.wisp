# STDLIB parse_csv_line: a separator that is a quote is a panic (not bad data)
print(parse_csv_line("a,b", "\""))

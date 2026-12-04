print(parse_csv_line("\"Smith, J,12.50") catch e { e })
print(parse_csv_line("\"Smith\" J,12.50") catch e { e })

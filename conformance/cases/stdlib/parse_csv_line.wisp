print(parse_csv_line("\"Smith, J\",12.50"))
print(parse_csv_line("\"the \"\"best\"\" pen\",,3"))
print(parse_csv_line("Müller;\"4,50\"", ";"))
print(parse_csv_line(""))

# Wisp conformance coverage

Every rule of docs/SPEC.md, and the conformance cases that test it. A rule
with no case is a **gap**. Case names are `area/name` under `conformance/cases/`.

State on 25 November 2026: sections 7 (errors, drop rule, messages) and 9
(modules) are mapped. Sections 2 to 6 and 8 are not mapped yet: their cases
exist (lexical/, bindings/, operators/, ...) but nobody has checked them
sentence by sentence. Until they are, this file does not say they are covered.

## 7. Errors

| rule | cases |
|------|-------|
| `ok(v)` / `err(v)` hold any value | errors/ok_and_err_hold_any_value, errors/err_reason_can_be_any_value |
| `e?` unwraps ok | errors/question_unwraps_ok |
| `e?` on err leaves the enclosing function | errors/question_propagates, errors/question_propagates_two_levels, errors/question_leaves_only_the_enclosing_function, errors/question_inside_catch_block |
| `?` at top level: `error: ` + text of reason, exit 1 | errors/question_at_top_level_err_exits_1, errors/question_at_top_level_err_any_reason, errors/question_at_top_level_inside_if_exits_1, errors/question_at_top_level_inside_loop_exits_1, messages/top_level_err_prints_error_and_the_reason, messages/top_level_err_with_a_non_string_reason |
| `?` on a non-result is a panic | errors/question_on_non_result_is_a_panic |
| `catch`: ok gives the value, err binds the reason, block value | errors/catch_ok_gives_value, errors/catch_err_binds_reason, errors/catch_block_value_is_last_expression, errors/catch_block_not_run_on_ok, errors/catch_chain, errors/catch_name_is_scoped_to_block |
| `catch` on a non-result is a panic | errors/catch_on_non_result_is_a_panic |
| `let _ = e` discards every result in e | errors/let_underscore_is_the_way_to_discard, errors/explicit_discard_of_a_bound_result, errors/explicit_discard_of_a_list_of_results |
| a result stays unhandled when bound, stored, passed, returned | errors/passing_to_a_function_does_not_handle, errors/unhandled_in_list_panics_at_program_end, errors/unhandled_in_map_panics_at_program_end, errors/unhandled_inside_ok_panics_at_program_end |
| handles 1: `?` and `catch` | errors/let_then_question_mark_handles, errors/let_then_catch_handles |
| handles 2: match against ok()/err(), even if that arm does not match | errors/let_then_match_handles, errors/match_handles_even_when_the_ok_arm_does_not_match |
| `_` and a plain name in an arm handle nothing | errors/wildcard_arm_does_not_handle, errors/plain_name_arm_does_not_handle |
| handles 3: `==` and `!=`, every result inside both operands | errors/equality_handles_both_sides, errors/not_equal_alone_handles, errors/equality_handles_results_inside_lists |
| handles 4: print, str, interpolation | errors/print_handles_what_it_shows, errors/interpolation_and_str_handle |
| handles 5: is_ok, is_err, unwrap_or, map_ok, map_err, and_then; the last three return a new unhandled one | errors/is_ok_handles, errors/is_err_handles, errors/unwrap_or_handles, errors/map_ok_gives_a_new_unhandled_result, errors/map_err_gives_a_new_unhandled_result, errors/and_then_gives_a_new_unhandled_result |
| handles 6: `let _ = e` | (see above) |
| not type(r), not len(rs), not a fn of yours | errors/type_of_a_result_does_not_handle_it, errors/len_of_a_list_of_results_does_not_handle, errors/passing_to_a_function_does_not_handle |
| point 1: expression statement holding one | errors/drop_call_result_as_statement, errors/drop_in_middle_of_function, errors/drop_inside_if_block_not_last, errors/drop_if_statement_in_middle_of_function, errors/drop_match_statement_giving_a_result, errors/if_statement_giving_a_result_is_a_drop, errors/list_holding_unhandled_result_as_statement_is_a_drop, errors/one_unhandled_among_handled_still_panics, errors/drop_ok_at_top_level_is_a_panic, errors/drop_err_at_top_level_is_a_panic_not_exit_1, errors/drop_last_statement_of_program |
| point 1 exception: last statement of a block whose value is used | errors/result_as_function_value_is_not_a_drop, errors/result_in_if_expression_is_not_a_drop, errors/result_in_match_arm_is_not_a_drop, errors/result_in_catch_block_is_not_a_drop, errors/handled_result_as_statement_is_not_a_drop |
| point 1: every statement of a loop body is checked | errors/drop_in_loop_body, errors/drop_last_statement_of_loop_body |
| point 2: end of block by last statement, return, break, continue, `?` | errors/unhandled_let_panics_when_function_block_ends, errors/unhandled_let_panics_when_if_block_ends, errors/unhandled_let_panics_at_end_of_loop_iteration, errors/unhandled_let_panics_on_early_return, errors/unhandled_let_panics_on_break, errors/unhandled_let_panics_on_continue, errors/unhandled_let_panics_when_question_mark_leaves, errors/unhandled_var_panics_when_block_ends, errors/second_let_name_in_inner_block_must_be_satisfied_there |
| point 2: names checked in order of declaration | messages/end_of_block_checks_names_in_declaration_order |
| point 2: a result leaving with the block value / return / `?` is not lost | errors/result_leaving_as_block_value_is_not_lost, errors/result_leaving_by_return_is_not_lost, errors/result_leaving_inside_a_list_is_not_lost, errors/result_passed_to_function_is_consumed |
| point 2: parameters, for, catch and pattern names are not checked | errors/parameter_is_not_checked_at_block_end, errors/for_name_is_not_checked_at_block_end, errors/catch_name_is_not_checked_at_block_end, errors/pattern_name_is_not_checked_at_block_end |
| point 2: top-level names of an imported file are not checked | modules/module_names_are_not_checked_when_it_ends |
| top level is not a block: top-level `?` still exits 1 | errors/top_level_question_mark_still_exits_1 |
| point 3: end of program | errors/unhandled_let_at_top_level_panics_at_program_end, errors/unhandled_temporary_panics_no_later_than_program_end, errors/unhandled_var_overwritten_panics_no_later_than_program_end |
| point 3: what was printed stays printed | errors/drop_keeps_earlier_output |
| point 3: a program ending with exit 1 is not checked again | errors/program_ending_with_exit_1_is_not_checked_again |
| point 3: a program ending with another panic is not checked again | **gap** (only visible on stderr: needs a .err case) |
| never panic for a result still reachable | errors/let_then_match_handles, errors/list_of_results_each_handled_in_a_loop (partly) |
| panic: `panic: file:line:column:`, exit 2 | messages/panic_in_operator_points_at_the_operator, messages/panic_in_library_call_points_at_the_function_name, messages/calling_a_non_function_points_at_its_name, messages/panic_in_a_user_function_points_inside_it, messages/panic_in_pipeline_points_at_the_called_name, messages/put_out_of_range_points_at_put, messages/wrong_number_of_arguments_points_at_the_called_name |
| a column counts code points | messages/column_counts_code_points_not_bytes, messages/a_tab_is_one_column, messages/panic_inside_interpolation_counts_columns_in_the_file |
| syntax error: `syntax error: file:line:column:`, before anything runs | messages/syntax_error_points_at_the_unexpected_token, messages/syntax_error_unescaped_brace_in_string_pattern_runs_nothing |
| unhandled at a statement: position of the statement | messages/unhandled_at_statement_points_at_the_statement |
| unhandled at end of block / program: where the result was made | messages/unhandled_at_end_of_block_points_where_it_was_made, messages/unhandled_at_end_of_program_points_where_it_was_made |
| panic in an imported file: position in that file | messages/panic_in_module_gives_the_module_file_and_position |
| `<stdin>` as the file name of a program read from standard input | **gap** (the runner always passes a file) |
| a panic cannot be caught; it stops at once | errors/panic_cannot_be_caught, errors/panic_stops_at_once, errors/panic_inside_function_stops_program |
| exit 0 on a normal end | errors/exit_code_0_on_normal_end |

Holes in the text of section 7 itself (not testable until written down):
- where a syntax error points (the `=` of `let = 5`? the `let`?);
- where a result made inside a library call (`map(xs, parse_int)`) was "made";
- whether a syntax error inside an imported file starts with `panic:` or `syntax error:`;
- "the full path for an imported file" differs per machine; the cases use `{dir}`.

## 9. Modules

| rule | cases |
|------|-------|
| `import "p" as name` runs p.wisp, binds a map | modules/a_module_is_a_map_of_its_names |
| path relative to the importing file | modules/import_is_relative_to_the_importing_file |
| a second import reuses the first run | modules/a_module_runs_once |
| names starting with `_` are not exported | modules/underscore_names_are_not_exported |
| top-level vars are never exported | modules/top_level_var_is_not_exported |
| import cycles are a panic | modules/import_cycle_is_a_panic |
| a missing file is a panic | modules/missing_module_is_a_panic (**not written in SPEC 9**: the case expects a panic, exit 2) |
| `fn` names are exported | modules/a_module_is_a_map_of_its_names |
| SPEC 9 still says "lands in 0.2" and "in 0.1 import is reserved" | **stale text**: modules are in the interpreter since 19 November |

Run: 2026-11-28T20:46:36
Model: dev-model-alpha
Cases: 104
Pass: 103/104 (99.0%)
Fail: 1  Guardrail saved: 0  Error: 0

By topic:
  T1_tool_selection      36/36 (100.0%) fail=0 saved=0
  T2_arguments           26/26 (100.0%) fail=0 saved=0
  T3_clarify_vs_guess    10/10 (100.0%) fail=0 saved=0
  T4_off_topic           20/20 (100.0%) fail=0 saved=0
  T9_reimbursement       11/12 (91.7%) fail=1 saved=0

By tier:
  real                   88/89 (98.9%)
  smoke                  15/15 (100.0%)

By language:
  en                     95/96 (99.0%)
  hinglish               8/8 (100.0%)

Tool metrics (expected vs actual):
  tool                       prec    rec     f1   tp   fp   fn
  add_expenses               1.00   1.00   1.00   29    0    0
  add_friend                 1.00   1.00   1.00    3    0    0
  add_group_expense          1.00   1.00   1.00    1    0    0
  add_work_expense           1.00   1.00   1.00    2    0    0
  ask_manager                1.00   1.00   1.00    1    0    0
  ask_policy                 1.00   1.00   1.00    2    0    0
  cancel_split               1.00   1.00   1.00    1    0    0
  claim_answer               0.67   1.00   0.80    2    1    0
  create_group               1.00   1.00   1.00    1    0    0
  daily_breakdown            1.00   1.00   1.00    1    0    0
  expense_details            0.00   0.00   0.00    0    0    1
  get_budgets                1.00   1.00   1.00    5    0    0
  get_expenses               1.00   0.50   0.67    2    0    2
  group_summary              1.00   1.00   1.00    1    0    0
  join_company               1.00   1.00   1.00    1    0    0
  list_friends               1.00   1.00   1.00    1    0    0
  list_work_expenses         1.00   1.00   1.00    1    0    0
  monthly_trend              1.00   1.00   1.00    1    0    0
  move_to_reimbursement      1.00   1.00   1.00    1    0    0
  my_claims                  1.00   1.00   1.00    1    0    0
  my_dues                    1.00   1.00   1.00    1    0    0
  pay_friend                 1.00   1.00   1.00    3    0    0
  remove_budget              1.00   1.00   1.00    1    0    0
  remove_friend              1.00   1.00   1.00    1    0    0
  remove_work_expense        1.00   1.00   1.00    1    0    0
  respond_to_user            1.00   1.00   1.00   25    0    0
  set_budget                 1.00   1.00   1.00    2    0    0
  settle_group               1.00   1.00   1.00    1    0    0
  spending_summary           1.00   1.00   1.00    2    0    0
  split_bills                1.00   1.00   1.00    4    0    0
  split_expense              1.00   1.00   1.00   11    0    0
  submit_claim               1.00   1.00   1.00    1    0    0
  undo_last_expense          1.00   1.00   1.00    1    0    0

Failures:
  T5-014   fail   expected=['expense_details'] actual=['claim_answer']  forbidden tool called: claim_answer

# Development evaluation (restricted interpreter)

Source `dev_runs.json` SHA-256: `04daad45312c2639e07af55566a7c64def76764a3544a6b3280cb70a5570a74b`

| Metric | Original | Current |
|---|---:|---:|
| attempts | 60 | 60 |
| correct | 11 | 14 |
| incorrect_answer | 19 | 27 |
| execution_error | 24 | 15 |
| missing_function | 4 | 3 |
| crash | 2 | 0 |
| ungraded | 0 | 1 |
| failed | 49 | 45 |
| rate_ungraded_as_fail | 18.3 | 23.3 |
| rate_best | 18.3 | 25.0 |
| llm_calls | 134 | 160 |
| input_tokens | 38661 | 42322 |
| output_tokens | 40734 | 42573 |
| latency_median_s | 5.1 | 7.6 |
| latency_p90_s | 9.6 | 11.9 |

| Comparison (current - original) | Points | Relative % |
|---|---:|---:|
| ungraded_as_fail | 5.0 | 27.3 |
| worst_for_current | 5.0 | 27.3 |
| best_for_current | 6.7 | 36.4 |

| Task | Original | Current |
|---|---:|---:|
| T001 | 0/3 | 0/3 |
| T002 | 0/3 | 0/3 |
| T003 | 0/3 | 0/3 |
| T004 | 0/3 | 0/3 |
| T005 | 0/3 | 0/3 |
| T021 | 0/3 | 1/3 |
| T022 | 0/3 | 0/3 |
| T023 | 0/3 | 1/3 |
| T024 | 0/3 | 0/3 |
| T025 | 0/3 | 0/3 |
| T041 | 1/3 | 2/3 |
| T042 | 2/3 | 1/3 |
| T043 | 2/3 | 3/3 |
| T044 | 3/3 | 3/3 |
| T045 | 3/3 | 3/3 |
| T061 | 0/3 | 0/3 |
| T062 | 0/3 | 0/3 |
| T063 | 0/3 | 0/3 |
| T064 | 0/3 | 0/3 |
| T065 | 0/3 | 0/3 |

## Runs that did not pass

- original:1:T001: incorrect_answer: wrong for args [[308.0], [208.0]]; wrong or missing ANSWER line
- original:1:T002: incorrect_answer: wrong or missing ANSWER line (code not graded: power limit)
- original:1:T003: incorrect_answer: wrong or missing ANSWER line (code not graded: power limit)
- original:1:T004: incorrect_answer: wrong for args [[203.01999999999998], [103.02]]; wrong or missing ANSWER line
- original:1:T005: incorrect_answer: wrong for args [[185.5], [85.5]]; wrong or missing ANSWER line
- original:1:T021: missing_function: no fenced block defines the function
- original:1:T022: execution_error: ['ValueError']: wrong for args [['Plan A', 18], ['Plan A', 0], ['Plan A', 23]]; wrong or missing ANSWER line
- original:1:T023: execution_error: ['ValueError']: wrong for args [['Plan B', 21], ['Plan B', 0], ['Plan B', 26]]; wrong or missing ANSWER line
- original:1:T024: incorrect_answer: wrong or missing ANSWER line (code not graded: assignment target)
- original:1:T025: execution_error: ['TypeError']: wrong for args [['Plan B', 27], ['Plan B', 0], ['Plan B', 32]]; wrong or missing ANSWER line
- original:1:T041: crash: JSONDecodeError: Unterminated string starting at: line 5 column 17 (char 81)
- original:1:T061: execution_error: ['TypeError']: wrong for args [[]]
- original:1:T062: execution_error: ['TypeError']: wrong for args [[]]
- original:1:T063: execution_error: ['TypeError']: wrong for args [[]]
- original:1:T064: execution_error: ['TypeError']: wrong for args [[]]
- original:1:T065: execution_error: ['TypeError']: wrong for args [[]]
- current:1:T001: incorrect_answer: wrong or missing ANSWER line
- current:1:T002: missing_function: no fenced block defines the function
- current:1:T003: incorrect_answer: wrong or missing ANSWER line
- current:1:T004: missing_function: no fenced block defines the function
- current:1:T005: incorrect_answer: wrong or missing ANSWER line
- current:1:T022: execution_error: ['ValueError']: wrong for args [['Plan A', 18], ['Plan A', 0], ['Plan A', 23]]; wrong or missing ANSWER line
- current:1:T024: execution_error: ['ValueError']: wrong for args [['Plan A', 24], ['Plan A', 0], ['Plan A', 29], ['Plan B', 24]]; wrong or missing ANSWER line
- current:1:T025: execution_error: ['NameError']: wrong for args [['Plan B', 27], ['Plan B', 0], ['Plan B', 32]]; wrong or missing ANSWER line
- current:1:T061: incorrect_answer: wrong for args [[]]
- current:1:T062: ungraded: import re
- current:1:T063: execution_error: ['TypeError']: wrong for args [[]]
- current:1:T064: incorrect_answer: wrong for args [[]]
- current:1:T065: incorrect_answer: wrong for args [[]]
- current:2:T001: incorrect_answer: wrong or missing ANSWER line
- current:2:T002: missing_function: no fenced block defines the function
- current:2:T003: incorrect_answer: wrong or missing ANSWER line
- current:2:T004: incorrect_answer: wrong or missing ANSWER line
- current:2:T005: incorrect_answer: wrong or missing ANSWER line
- current:2:T021: incorrect_answer: wrong for args [['Plan A', 0], ['Plan A', 20]]
- current:2:T022: execution_error: ['ValueError']: wrong for args [['Plan A', 18], ['Plan A', 0], ['Plan A', 23], ['Plan B', 18]]; wrong or missing ANSWER line
- current:2:T023: execution_error: ['ValueError']: wrong for args [['Plan B', 21], ['Plan B', 0], ['Plan B', 26]]; wrong or missing ANSWER line
- current:2:T024: execution_error: ['ValueError']: wrong for args [['Plan A', 24], ['Plan A', 0], ['Plan A', 29], ['Plan B', 24]]; wrong or missing ANSWER line
- current:2:T025: incorrect_answer: wrong for args [['Plan B', 0], ['Plan B', 32]]
- current:2:T042: incorrect_answer: wrong for args [[-10], [-4], [-2], [0], [3], [10], [14], [15], [30]]
- current:2:T061: execution_error: ['TypeError']: wrong for args [[]]
- current:2:T062: execution_error: ['TypeError']: wrong for args [[]]
- current:2:T063: incorrect_answer: wrong for args [[]]
- current:2:T064: incorrect_answer: wrong for args [[]]
- current:2:T065: incorrect_answer: wrong for args [[]]
- original:2:T001: incorrect_answer: wrong for args [[308.0], [208.0]]; wrong or missing ANSWER line
- original:2:T002: incorrect_answer: wrong or missing ANSWER line (code not graded: power limit)
- original:2:T003: incorrect_answer: wrong for args [[136.91]]; wrong or missing ANSWER line
- original:2:T004: incorrect_answer: wrong for args [[103.01]]; wrong or missing ANSWER line
- original:2:T005: incorrect_answer: wrong for args [[185.5], [85.5], [85.49]]; wrong or missing ANSWER line
- original:2:T021: execution_error: ['ValueError']: wrong for args [['Plan A', 15], ['Plan A', 0], ['Plan A', 20]]; wrong or missing ANSWER line
- original:2:T022: incorrect_answer: wrong or missing ANSWER line (code not graded: attribute .items)
- original:2:T023: execution_error: ['ValueError']: wrong for args [['Plan B', 21], ['Plan B', 0], ['Plan B', 26]]; wrong or missing ANSWER line
- original:2:T024: execution_error: ['TypeError']: wrong for args [['Plan A', 24], ['Plan A', 0], ['Plan A', 29]]; wrong or missing ANSWER line
- original:2:T025: execution_error: ['ValueError']: wrong for args [['Plan B', 27], ['Plan B', 0], ['Plan B', 32]]; wrong or missing ANSWER line
- original:2:T061: execution_error: ['TypeError']: wrong for args [[]]
- original:2:T062: execution_error: ['TypeError']: wrong for args [[]]
- original:2:T063: execution_error: ['TypeError']: wrong for args [[]]
- original:2:T064: execution_error: ['TypeError']: wrong for args [[]]
- original:2:T065: execution_error: ['TypeError']: wrong for args [[]]
- original:3:T001: incorrect_answer: wrong for args [[208.0]]; wrong or missing ANSWER line
- original:3:T002: incorrect_answer: wrong or missing ANSWER line (code not graded: power limit)
- original:3:T003: incorrect_answer: wrong or missing ANSWER line (code not graded: power limit)
- original:3:T004: incorrect_answer: wrong for args [[203.01999999999998], [103.02]]; wrong or missing ANSWER line
- original:3:T005: incorrect_answer: wrong or missing ANSWER line (code not graded: power limit)
- original:3:T021: incorrect_answer: wrong for args [['Plan A', 15], ['Plan A', 0], ['Plan A', 20], ['Plan B', 15], ['Plan C', 15]]; wrong or missing ANSWER line
- original:3:T022: execution_error: ['ValueError']: wrong for args [['Plan A', 18], ['Plan A', 0], ['Plan A', 23]]; wrong or missing ANSWER line
- original:3:T023: missing_function: no fenced block defines the function
- original:3:T024: execution_error: ['ValueError']: wrong for args [['Plan A', 24], ['Plan A', 0], ['Plan A', 29]]; wrong or missing ANSWER line
- original:3:T025: execution_error: ['ValueError']: wrong for args [['Plan B', 27], ['Plan B', 0], ['Plan B', 32]]; wrong or missing ANSWER line
- original:3:T041: missing_function: no fenced block defines the function
- original:3:T042: missing_function: no fenced block defines the function
- original:3:T043: crash: JSONDecodeError: Expecting property name enclosed in double quotes: line 3 column 33 (char 40)
- original:3:T061: execution_error: ['TypeError']: wrong for args [[]]
- original:3:T062: execution_error: ['TypeError']: wrong for args [[]]
- original:3:T063: execution_error: ['TypeError']: wrong for args [[]]
- original:3:T064: incorrect_answer: wrong for args [[]]
- original:3:T065: execution_error: ['NameError']: wrong for args [[]]
- current:3:T001: incorrect_answer: wrong or missing ANSWER line
- current:3:T002: incorrect_answer: wrong or missing ANSWER line
- current:3:T003: incorrect_answer: wrong or missing ANSWER line
- current:3:T004: incorrect_answer: wrong or missing ANSWER line
- current:3:T005: incorrect_answer: wrong or missing ANSWER line
- current:3:T021: incorrect_answer: wrong for args [['Plan A', 0], ['Plan A', 20]]
- current:3:T022: execution_error: ['ValueError']: wrong for args [['Plan A', 18], ['Plan A', 0], ['Plan A', 23]]; wrong or missing ANSWER line
- current:3:T023: incorrect_answer: wrong for args [['Plan B', 0], ['Plan B', 26]]
- current:3:T024: execution_error: ['ValueError']: wrong for args [['Plan A', 24], ['Plan A', 0], ['Plan A', 29]]; wrong or missing ANSWER line
- current:3:T025: incorrect_answer: wrong for args [['Plan B', 0], ['Plan B', 32]]
- current:3:T041: incorrect_answer: wrong for args [[-10], [-4], [30]]
- current:3:T042: incorrect_answer: wrong for args [[-10], [-4], [-2], [0], [3], [10], [14], [15], [30]]
- current:3:T061: execution_error: ['TypeError']: wrong for args [[]]
- current:3:T062: execution_error: ['TypeError']: wrong for args [[]]
- current:3:T063: execution_error: ['TypeError']: wrong for args [[]]
- current:3:T064: incorrect_answer: wrong for args [[]]
- current:3:T065: execution_error: ['TypeError']: wrong for args [[]]

Development set only: 4 task templates with 5 parameter sets and 3 trials each, so runs are not independent. This is not a general performance estimate.

| dataset | mode | n | engine | wall s (median of 5) | CPU s | speedup vs ref | K* | swaps | K* match | output-hash match | load avg |
|---|---|---|---|---|---|---|---|---|---|---|---|
| compas | nonfront | 7205 | reference | 2.1996 | 2.1994 | 1.0 | 2383666 | 2383666 | True | True | 1.83 |
| compas | nonfront | 7205 | p4_abort_unbounded | 0.0254 | 0.0254 | 86.6 | 2383666 | 2383666 | True | True | 1.85 |
| compas | nonfront | 7205 | p4_abort_1M | 0.0111 | 0.0111 | 198.16 | 2383666 | 1000000 | False | False | 1.85 |
| compas | nonfront | 7205 | p4_weighted_heap | 0.093 | 0.093 | 23.65 | 2383666 | 2383666 | True | False | 1.85 |
| compas | all | 7214 | reference | 2.2252 | 2.225 | 1.0 | 2391763 | 2391763 | True | True | 1.86 |
| compas | all | 7214 | p4_abort_unbounded | 0.0251 | 0.0251 | 88.65 | 2391763 | 2391763 | True | True | 1.87 |
| compas | all | 7214 | p4_abort_1M | 0.011 | 0.011 | 202.29 | 2391763 | 1000000 | False | False | 1.87 |
| compas | all | 7214 | p4_weighted_heap | 0.082 | 0.082 | 27.14 | 2391763 | 2391763 | True | False | 1.87 |
| german_credit | nonfront | 997 | reference | 0.0013 | 0.0013 | 1.0 | 0 | 0 | True | True | 1.87 |
| german_credit | nonfront | 997 | p4_abort_unbounded | 0.0001 | 0.0001 | 13.0 | 0 | 0 | True | True | 1.87 |
| german_credit | nonfront | 997 | p4_abort_1M | 0.0001 | 0.0001 | 13.0 | 0 | 0 | True | True | 1.87 |
| german_credit | nonfront | 997 | p4_weighted_heap | 0.0001 | 0.0001 | 13.0 | 0 | 0 | True | True | 1.87 |
| german_credit | all | 1000 | reference | 0.0015 | 0.0015 | 1.0 | 0 | 0 | True | True | 1.87 |
| german_credit | all | 1000 | p4_abort_unbounded | 0.0002 | 0.0002 | 7.5 | 0 | 0 | True | True | 1.87 |
| german_credit | all | 1000 | p4_abort_1M | 0.0001 | 0.0001 | 15.0 | 0 | 0 | True | True | 1.87 |
| german_credit | all | 1000 | p4_weighted_heap | 0.0002 | 0.0002 | 7.5 | 0 | 0 | True | True | 1.87 |
| law_school | nonfront | 18687 | reference | 4.0581 | 4.0574 | 1.0 | 4087015 | 4087015 | True | True | 1.85 |
| law_school | nonfront | 18687 | p4_abort_unbounded | 0.0419 | 0.0419 | 96.85 | 4087015 | 4087015 | True | True | 1.85 |
| law_school | nonfront | 18687 | p4_abort_1M | 0.012 | 0.012 | 338.17 | 4087015 | 1000000 | False | False | 1.85 |
| law_school | nonfront | 18687 | p4_weighted_heap | 0.1869 | 0.1869 | 21.71 | 4087015 | 4087015 | True | False | 1.85 |
| law_school | all | 18692 | reference | 3.8744 | 3.8736 | 1.0 | 4073897 | 4073897 | True | True | 1.87 |
| law_school | all | 18692 | p4_abort_unbounded | 0.0411 | 0.0411 | 94.27 | 4073897 | 4073897 | True | True | 1.88 |
| law_school | all | 18692 | p4_abort_1M | 0.0119 | 0.0119 | 325.58 | 4073897 | 1000000 | False | False | 1.89 |
| law_school | all | 18692 | p4_weighted_heap | 0.1824 | 0.1824 | 21.24 | 4073897 | 4073897 | True | False | 1.89 |

| dataset | mode | n | engine | wall s (median of 5) | CPU s | speedup vs ref | K* | swaps | K* match | output-hash match | load avg |
|---|---|---|---|---|---|---|---|---|---|---|---|
| compas | nonfront | 7205 | reference | 2.1633 | 2.163 | 1.0 | 2383666 | 2383666 | True | True | 1.85 |
| compas | nonfront | 7205 | p3_oddeven | 0.0374 | 0.0374 | 57.84 | 2383666 | 2383666 | True | False | 1.86 |
| compas | all | 7214 | reference | 2.2781 | 2.2764 | 1.0 | 2391763 | 2391763 | True | True | 1.87 |
| compas | all | 7214 | p3_oddeven | 0.0383 | 0.0383 | 59.48 | 2391763 | 2391763 | True | False | 1.89 |
| german_credit | nonfront | 997 | reference | 0.0012 | 0.0012 | 1.0 | 0 | 0 | True | True | 1.89 |
| german_credit | nonfront | 997 | p3_oddeven | 0.0001 | 0.0001 | 12.0 | 0 | 0 | True | True | 1.89 |
| german_credit | all | 1000 | reference | 0.0013 | 0.0013 | 1.0 | 0 | 0 | True | True | 1.89 |
| german_credit | all | 1000 | p3_oddeven | 0.0002 | 0.0002 | 6.5 | 0 | 0 | True | True | 1.89 |
| law_school | nonfront | 18687 | reference | 3.9783 | 3.9778 | 1.0 | 4087015 | 4087015 | True | True | 1.91 |
| law_school | nonfront | 18687 | p3_oddeven | 0.0513 | 0.0513 | 77.55 | 4087015 | 4087015 | True | False | 1.84 |
| law_school | all | 18692 | reference | 3.9397 | 3.9394 | 1.0 | 4073897 | 4073897 | True | True | 1.87 |
| law_school | all | 18692 | p3_oddeven | 0.0523 | 0.0523 | 75.33 | 4073897 | 4073897 | True | False | 1.89 |

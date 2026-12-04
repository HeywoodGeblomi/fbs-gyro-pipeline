| dataset | mode | n | engine | wall s (median of 5) | CPU s | speedup vs ref | K* | swaps | K* match | output-hash match | load avg |
|---|---|---|---|---|---|---|---|---|---|---|---|
| compas | nonfront | 7205 | reference | 2.2301 | 2.2298 | 1.0 | 2383666 | 2383666 | True | True | 1.66 |
| compas | nonfront | 7205 | p1_instrumented | 4.8883 | 4.8876 | 0.46 | 2383666 | 2383666 | True | True | 1.68 |
| compas | all | 7214 | reference | 2.1503 | 2.1501 | 1.0 | 2391763 | 2391763 | True | True | 1.68 |
| compas | all | 7214 | p1_instrumented | 4.8391 | 4.8385 | 0.44 | 2391763 | 2391763 | True | True | 1.71 |
| german_credit | nonfront | 997 | reference | 0.0011 | 0.0011 | 1.0 | 0 | 0 | True | True | 1.75 |
| german_credit | nonfront | 997 | p1_instrumented | 0.0012 | 0.0012 | 0.92 | 0 | 0 | True | True | 1.75 |
| german_credit | all | 1000 | reference | 0.0013 | 0.0013 | 1.0 | 0 | 0 | True | True | 1.75 |
| german_credit | all | 1000 | p1_instrumented | 0.0013 | 0.0013 | 1.0 | 0 | 0 | True | True | 1.75 |
| law_school | nonfront | 18687 | reference | 3.9365 | 3.9274 | 1.0 | 4087015 | 4087015 | True | True | 1.79 |
| law_school | nonfront | 18687 | p1_instrumented | 8.8665 | 8.8647 | 0.44 | 4087015 | 4087015 | True | True | 1.79 |
| law_school | all | 18692 | reference | 3.9327 | 3.9322 | 1.0 | 4073897 | 4073897 | True | True | 1.73 |
| law_school | all | 18692 | p1_instrumented | 9.0301 | 9.0291 | 0.44 | 4073897 | 4073897 | True | True | 1.66 |

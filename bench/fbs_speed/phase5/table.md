| dataset | mode | n | engine | wall s (median of 5) | CPU s | speedup vs ref | K* | swaps | K* match | output-hash match | load avg |
|---|---|---|---|---|---|---|---|---|---|---|---|
| compas | nonfront | 7205 | reference | 2.2916 | 2.2905 | 1.0 | 2383666 | 2383666 | True | True | 1.92 |
| compas | nonfront | 7205 | p5_permutation | 0.0014 | 0.0014 | 1636.86 | 2383666 | 2383666 | True | False | 1.92 |
| compas | nonfront | 7205 | p5_permutation_loopcheck | 0.0254 | 0.0254 | 90.22 | 2383666 | 2383666 | True | False | 1.92 |
| compas | all | 7214 | reference | 2.1202 | 2.1199 | 1.0 | 2391763 | 2391763 | True | True | 1.93 |
| compas | all | 7214 | p5_permutation | 0.0015 | 0.0015 | 1413.47 | 2391763 | 2391763 | True | False | 1.94 |
| compas | all | 7214 | p5_permutation_loopcheck | 0.026 | 0.026 | 81.55 | 2391763 | 2391763 | True | False | 1.94 |
| german_credit | nonfront | 997 | reference | 0.0012 | 0.0012 | 1.0 | 0 | 0 | True | True | 1.94 |
| german_credit | nonfront | 997 | p5_permutation | 0.0001 | 0.0001 | 12.0 | 0 | 0 | True | True | 1.94 |
| german_credit | nonfront | 997 | p5_permutation_loopcheck | 0.0002 | 0.0002 | 6.0 | 0 | 0 | True | True | 1.94 |
| german_credit | all | 1000 | reference | 0.0013 | 0.0013 | 1.0 | 0 | 0 | True | True | 1.94 |
| german_credit | all | 1000 | p5_permutation | 0.0002 | 0.0002 | 6.5 | 0 | 0 | True | True | 1.94 |
| german_credit | all | 1000 | p5_permutation_loopcheck | 0.0003 | 0.0003 | 4.33 | 0 | 0 | True | True | 1.94 |
| law_school | nonfront | 18687 | reference | 3.929 | 3.9274 | 1.0 | 4087015 | 4087015 | True | True | 2.17 |
| law_school | nonfront | 18687 | p5_permutation | 0.0032 | 0.0032 | 1227.81 | 4087015 | 4087015 | True | False | 2.08 |
| law_school | nonfront | 18687 | p5_permutation_loopcheck | 0.0444 | 0.0443 | 88.49 | 4087015 | 4087015 | True | False | 2.08 |
| law_school | all | 18692 | reference | 3.891 | 3.8901 | 1.0 | 4073897 | 4073897 | True | True | 2.78 |
| law_school | all | 18692 | p5_permutation | 0.0038 | 0.0038 | 1023.95 | 4073897 | 4073897 | True | False | 2.65 |
| law_school | all | 18692 | p5_permutation_loopcheck | 0.0439 | 0.0439 | 88.63 | 4073897 | 4073897 | True | False | 2.65 |

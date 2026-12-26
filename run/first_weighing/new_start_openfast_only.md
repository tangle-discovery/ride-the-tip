# The same machine in two codes

Written by `python run/compare.py`. This core against OpenFAST 4.2.1 with ROSCO, both with the weights and stiffness of the machine in the pictures, same wind file, same water at the pile.
Two codes that agree have solved the same equations alike. That is no proof that the equations are right: the test of that is `validation/measured/`.

## Turbulent wind of 12 m/s and waves. Blades that cannot twist (ElastoDyn), OpenFAST with a wake that takes time to answer

1 seed, 600 s each after the start. Hub wind together 1.0000, water together 1.0000 (1 is the same). Mean over the seeds; peaks with the range of the miss.

| worst first | highest, core / OpenFAST | miss | lowest | mean | spread | follow each other |
|---|---|---|---|---|---|---|
| sea bed sideways MNm | 76.23 / 109.88 | -31 % | -16.87 / -63.16 | 29.17 / 27.82 | -35 % | 0.39 |
| tower top sideways m | -0.07 / -0.07 | +15 % | -0.32 / -0.28 | -0.19 / -0.18 | +19 % | 0.71 |
| tower top m | 1.20 / 1.06 | +12 % | 0.10 / 0.11 | 0.50 / 0.50 | +5 % | 0.96 |
| tower base MNm | 280.23 / 256.41 | +9 % | 57.41 / 55.37 | 140.31 / 139.82 | +4 % | 0.95 |
| tower base sideways MNm | 53.49 / 51.77 | +3 % | 1.34 / -5.65 | 27.45 / 26.43 | +8 % | 0.66 |
| power MW | 15.98 / 16.09 | -1 % | 13.09 / 12.82 | 14.97 / 14.97 | -8 % | 0.97 |
| root flap 2 MNm | 76.22 / 70.74 | +8 % | 13.13 / 13.24 | 44.03 / 43.35 | +3 % | 0.98 |
| pitch deg | 10.78 / 10.86 | -1 % | 0.12 / 0.00 | 6.51 / 6.40 | -6 % | 0.99 |
| sea bed MNm | 430.19 / 404.69 | +6 % | 74.30 / 72.66 | 216.09 / 216.06 | +0 % | 0.94 |
| root edge 2 MNm | 31.55 / 29.74 | +6 % | -18.44 / -17.71 | 6.03 / 6.22 | +0 % | 1.00 |
| rpm | 8.05 / 8.11 | -1 % | 7.07 / 6.98 | 7.55 / 7.55 | -6 % | 0.96 |
| root flap 3 MNm | 77.20 / 73.03 | +6 % | 11.65 / 12.29 | 44.00 / 43.32 | +3 % | 0.98 |
| root flap MNm | 73.09 / 71.47 | +2 % | 12.04 / 12.49 | 43.98 / 43.30 | +3 % | 0.98 |
| root edge MNm | 30.69 / 30.13 | +2 % | -18.57 / -18.72 | 5.87 / 6.06 | +0 % | 1.00 |
| root edge 3 MNm | 31.08 / 30.76 | +1 % | -18.46 / -18.04 | 6.00 / 6.19 | +0 % | 1.00 |
| tip out of plane m | 20.46 / 20.29 | +1 % | 3.22 / 3.51 | 10.98 / 10.98 | +1 % | 0.98 |

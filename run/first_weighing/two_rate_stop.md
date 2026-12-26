# The same machine in two codes

Written by `python run/compare.py`. This core against OpenFAST 4.2.1 with ROSCO, both with the weights and stiffness of the machine in the pictures, same wind file, same water at the pile.
Two codes that agree have solved the same equations alike. That is no proof that the equations are right: the test of that is `validation/measured/`.

## Grid lost at 120 s in an even wind of 13 m/s, with waves. Blades that cannot twist (ElastoDyn), OpenFAST with a wake that takes time to answer

Blades turn out in both codes: 2 degrees a second from 0 s; 0.5 degrees a second from 2 s. 1 seed, 85 s each after the start. water together 1.0000 (1 is the same). Mean over the seeds; peaks with the range of the miss.

| worst first | highest, core / OpenFAST | miss | lowest | mean | spread | follow each other |
|---|---|---|---|---|---|---|
| sea bed sideways MNm | 93.04 / 117.07 | -21 % | -71.91 / -61.61 | 2.72 / 5.59 | -1 % | 0.88 |
| tower base sideways MNm | 39.68 / 49.02 | -19 % | -31.60 / -36.16 | 4.28 / 4.56 | -12 % | 0.97 |
| tower top sideways m | 0.13 / 0.15 | +3 % | -0.21 / -0.21 | -0.02 / -0.03 | -10 % | 0.98 |
| sea bed MNm | 202.04 / 204.06 | -6 % | -251.64 / -267.16 | -93.31 / -94.73 | -2 % | 1.00 |
| tower base MNm | 120.57 / 121.07 | -5 % | -198.74 / -210.01 | -96.10 / -97.23 | -2 % | 1.00 |
| root flap MNm | 44.57 / 42.71 | +4 % | -11.92 / -13.74 | 1.70 / 1.09 | -0 % | 1.00 |
| tip out of plane m | 10.93 / 10.52 | +4 % | -5.66 / -6.69 | -0.89 / -1.06 | -3 % | 1.00 |
| root flap 3 MNm | 43.61 / 41.97 | +4 % | -13.19 / -13.74 | 1.83 / 1.25 | -1 % | 1.00 |
| tower top m | 0.40 / 0.39 | -4 % | -1.23 / -1.28 | -0.72 / -0.72 | -1 % | 1.00 |
| root flap 2 MNm | 43.80 / 42.48 | +3 % | -11.94 / -12.39 | 2.15 / 1.49 | +0 % | 1.00 |
| root edge MNm | 21.33 / 20.91 | +2 % | -20.46 / -20.72 | 1.24 / 1.22 | -2 % | 0.99 |
| root edge 3 MNm | 26.21 / 26.32 | -0 % | -20.03 / -20.25 | -0.44 / -0.61 | -2 % | 0.99 |
| root edge 2 MNm | 26.20 / 26.36 | -1 % | -20.46 / -20.68 | -0.13 / 0.06 | -2 % | 0.99 |
| power MW | 15.01 / 15.01 | +0 % | 0.00 / 0.00 | 0.89 / 0.88 | +0 % | 0.99 |
| rpm | 8.70 / 8.68 | +0 % | 1.50 / 1.52 | 4.21 / 4.19 | +0 % | 1.00 |
| pitch deg | 51.39 / 51.36 | +0 % | 8.37 / 8.35 | 30.00 / 29.97 | +0 % | 1.00 |

## Grid lost at 120 s in an even wind of 13 m/s, with waves. Blades that bend and twist (BeamDyn), OpenFAST with a wake that answers at once

Blades turn out in both codes: 2 degrees a second from 0 s; 0.5 degrees a second from 2 s. 1 seed, 85 s each after the start. water together 1.0000 (1 is the same). Mean over the seeds; peaks with the range of the miss.

| worst first | highest, core / OpenFAST | miss | lowest | mean | spread | follow each other |
|---|---|---|---|---|---|---|
| sea bed sideways MNm | 86.95 / 114.12 | -24 % | -60.70 / -56.67 | 3.01 / 6.02 | -12 % | 0.85 |
| tower base sideways MNm | 36.24 / 44.69 | -19 % | -24.84 / -28.70 | 4.51 / 4.91 | -24 % | 0.95 |
| tower top sideways m | 0.10 / 0.14 | +12 % | -0.23 / -0.21 | -0.02 / -0.03 | -21 % | 0.96 |
| tip twist deg | 0.40 / -0.02 | -18 % | -5.52 / -6.70 | -1.48 / -1.69 | -3 % | 0.96 |
| tip out of plane m | 9.69 / 9.55 | +1 % | -5.30 / -7.86 | -1.17 / -1.53 | -15 % | 0.96 |
| sea bed MNm | 206.54 / 212.71 | -9 % | -275.44 / -303.30 | -92.42 / -92.16 | -3 % | 0.99 |
| tower base MNm | 123.65 / 125.77 | -4 % | -219.20 / -228.48 | -95.74 / -95.44 | -3 % | 1.00 |
| root flap 3 MNm | 42.40 / 40.91 | +4 % | -9.86 / -13.42 | 1.53 / 0.90 | -3 % | 1.00 |
| root flap MNm | 42.80 / 41.80 | +2 % | -9.31 / -11.23 | 1.38 / 0.73 | -3 % | 1.00 |
| root flap 2 MNm | 42.32 / 41.39 | +2 % | -9.02 / -11.69 | 1.76 / 1.06 | -2 % | 1.00 |
| tower top m | 0.41 / 0.41 | -2 % | -1.35 / -1.38 | -0.72 / -0.71 | -2 % | 1.00 |
| rpm | 8.60 / 8.62 | -0 % | 1.62 / 1.64 | 4.36 / 4.39 | -2 % | 1.00 |
| root edge 3 MNm | 26.05 / 26.35 | -1 % | -21.15 / -20.50 | 0.77 / 1.10 | -1 % | 0.98 |
| root edge MNm | 21.00 / 21.04 | -1 % | -20.68 / -21.22 | 0.81 / 0.57 | -1 % | 0.98 |
| power MW | 15.03 / 15.02 | +0 % | 0.00 / 0.00 | 0.89 / 0.88 | +1 % | 0.99 |
| pitch deg | 49.36 / 49.11 | +1 % | 6.30 / 6.08 | 27.97 / 27.72 | +0 % | 1.00 |
| root edge 2 MNm | 26.19 / 26.26 | -0 % | -21.44 / -20.78 | -0.93 / -0.95 | -0 % | 0.98 |

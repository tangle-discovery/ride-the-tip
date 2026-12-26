# The same machine in two codes

Written by `python run/compare.py`. This core against OpenFAST 4.2.1 with ROSCO, both with the weights and stiffness of the machine in the pictures, same wind file, same water at the pile.
Two codes that agree have solved the same equations alike. That is no proof that the equations are right: the test of that is `validation/measured/`.

## Grid lost at 120 s in an even wind of 13 m/s, with waves. Blades that bend and twist (BeamDyn), OpenFAST with a wake that answers at once

1 seed, 85 s each after the start. water together 1.0000 (1 is the same). Mean over the seeds; peaks with the range of the miss.

| worst first | highest, core / OpenFAST | miss | lowest | mean | spread | follow each other |
|---|---|---|---|---|---|---|
| tower base sideways MNm | 36.24 / 65.02 | -44 % | -26.57 / -32.56 | 2.38 / 2.88 | -20 % | 0.42 |
| tower top sideways m | 0.11 / 0.15 | -38 % | -0.23 / -0.38 | -0.01 / -0.02 | -17 % | 0.48 |
| tip twist deg | 0.82 / 1.39 | -24 % | -4.98 / -6.59 | -0.62 / -1.24 | +4 % | 0.86 |
| tip out of plane m | 9.69 / 9.54 | -17 % | -9.29 / -11.73 | -0.39 / -0.40 | -7 % | 0.98 |
| sea bed sideways MNm | 86.95 / 104.08 | -16 % | -74.25 / -57.37 | -0.41 / 3.39 | -8 % | 0.41 |
| root edge 2 MNm | 26.19 / 26.29 | -0 % | -21.42 / -20.74 | -0.28 / -4.07 | -12 % | 0.95 |
| root edge 3 MNm | 26.05 / 26.32 | -1 % | -21.15 / -20.53 | -7.79 / -4.90 | +10 % | 0.94 |
| root flap 3 MNm | 42.40 / 40.79 | +4 % | -28.22 / -28.97 | 1.38 / 1.13 | -0 % | 1.00 |
| root flap MNm | 42.80 / 41.69 | +3 % | -26.56 / -28.08 | 1.27 / 1.23 | -2 % | 1.00 |
| tower top m | 0.41 / 0.45 | +2 % | -2.14 / -2.09 | -0.76 / -0.74 | -0 % | 0.99 |
| sea bed MNm | 206.54 / 207.36 | -2 % | -485.75 / -497.17 | -100.69 / -98.81 | -1 % | 0.99 |
| root edge MNm | 21.00 / 21.03 | -2 % | -20.52 / -21.49 | 8.95 / 9.90 | +1 % | 0.98 |
| rpm | 8.50 / 8.60 | -1 % | 0.03 / 0.03 | 1.98 / 2.02 | -2 % | 1.00 |
| root flap 2 MNm | 42.32 / 41.53 | +2 % | -25.39 / -25.96 | 2.56 / 2.08 | +0 % | 1.00 |
| tower base MNm | 123.65 / 134.04 | +1 % | -371.75 / -366.93 | -102.47 / -100.88 | -1 % | 0.99 |
| power MW | 15.03 / 15.04 | -0 % | 0.00 / 0.00 | 0.89 / 0.88 | +0 % | 0.99 |
| pitch deg | 90.06 / 90.00 | +0 % | 6.30 / 6.01 | 64.49 / 64.37 | -0 % | 1.00 |

## Grid lost at 120 s in an even wind of 13 m/s, with waves. Blades that cannot twist (ElastoDyn), OpenFAST with a wake that takes time to answer

1 seed, 85 s each after the start. water together 1.0000 (1 is the same). Mean over the seeds; peaks with the range of the miss.

| worst first | highest, core / OpenFAST | miss | lowest | mean | spread | follow each other |
|---|---|---|---|---|---|---|
| tower top sideways m | 0.17 / 0.18 | -39 % | -0.21 / -0.35 | -0.01 / -0.02 | -11 % | 0.70 |
| tower base sideways MNm | 39.84 / 59.65 | -33 % | -36.89 / -36.62 | 2.27 / 2.55 | -14 % | 0.67 |
| sea bed sideways MNm | 93.04 / 105.94 | -12 % | -88.69 / -58.51 | -0.54 / 2.96 | -3 % | 0.62 |
| sea bed MNm | 202.04 / 200.01 | -5 % | -505.41 / -534.48 | -101.01 / -101.89 | -7 % | 0.99 |
| tower base MNm | 120.57 / 128.41 | -6 % | -382.77 / -406.49 | -102.61 / -103.33 | -7 % | 0.99 |
| tower top m | 0.40 / 0.42 | -5 % | -2.18 / -2.29 | -0.76 / -0.75 | -6 % | 0.99 |
| root flap MNm | 44.57 / 42.54 | +5 % | -30.82 / -34.60 | 1.58 / 1.17 | -2 % | 1.00 |
| tip out of plane m | 10.93 / 10.52 | -3 % | -9.84 / -11.24 | -0.22 / -0.28 | -5 % | 0.99 |
| root flap 3 MNm | 43.61 / 41.90 | +4 % | -31.90 / -36.06 | 1.50 / 1.20 | -1 % | 1.00 |
| root flap 2 MNm | 43.80 / 42.58 | +3 % | -34.74 / -35.39 | 2.86 / 2.64 | +1 % | 1.00 |
| root edge MNm | 21.33 / 20.91 | +2 % | -20.24 / -20.64 | 8.80 / 8.93 | -2 % | 1.00 |
| root edge 2 MNm | 26.20 / 26.37 | -1 % | -20.46 / -20.63 | 0.48 / 0.44 | -2 % | 1.00 |
| root edge 3 MNm | 26.21 / 26.30 | -0 % | -19.40 / -19.81 | -8.38 / -8.46 | -1 % | 1.00 |
| rpm | 8.57 / 8.64 | -1 % | 0.03 / 0.04 | 1.93 / 1.93 | -0 % | 1.00 |
| power MW | 15.01 / 15.04 | -0 % | 0.00 / 0.00 | 0.89 / 0.88 | +0 % | 0.99 |
| pitch deg | 90.06 / 90.00 | +0 % | 8.37 / 8.30 | 65.60 / 65.60 | -0 % | 1.00 |

## Turbulent wind of 12 m/s and waves. Blades that bend and twist (BeamDyn), OpenFAST with a wake that answers at once

3 seeds, 600 s each after the start. Hub wind together 1.0000, water together 1.0000 (1 is the same). Mean over the seeds; peaks with the range of the miss.

| worst first | highest, core / OpenFAST | miss | lowest | mean | spread | follow each other |
|---|---|---|---|---|---|---|
| tip twist deg | -3.32 / -0.89 | -17 % (-18 to -15) | -5.92 / -7.14 | -4.24 / -3.95 | -64 % | 0.17 |
| sea bed sideways MNm | 77.31 / 163.67 | -53 % (-54 to -51) | -21.97 / -110.17 | 29.07 / 27.14 | -60 % | -0.12 |
| tower base sideways MNm | 55.81 / 80.92 | -31 % (-34 to -25) | -1.57 / -31.15 | 27.39 / 25.91 | -53 % | -0.20 |
| tower top sideways m | -0.05 / 0.06 | -21 % (-24 to -15) | -0.32 / -0.41 | -0.19 / -0.18 | -51 % | -0.20 |
| power MW | 15.88 / 16.31 | -3 % (-3 to -1) | 13.69 / 12.99 | 14.98 / 14.93 | -30 % | 0.78 |
| rpm | 8.01 / 8.22 | -3 % (-3 to -1) | 7.18 / 7.03 | 7.56 / 7.55 | -19 % | 0.81 |
| sea bed MNm | 394.17 / 420.32 | -6 % (-11 to -4) | 47.34 / 22.69 | 219.33 / 222.87 | -13 % | 0.69 |
| pitch deg | 8.48 / 8.34 | +2 % (-1 to +4) | 0.03 / 0.00 | 4.45 / 4.13 | -12 % | 0.95 |
| tip out of plane m | 18.05 / 19.55 | -7 % (-10 to -6) | 2.16 / 1.94 | 9.96 / 10.21 | -11 % | 0.87 |
| root flap 2 MNm | 68.29 / 72.81 | -6 % (-9 to -4) | 15.65 / 16.00 | 42.51 / 42.52 | -2 % | 0.79 |
| tower base MNm | 251.21 / 250.17 | +0 % (-1 to +4) | 41.57 / 26.26 | 142.62 / 144.91 | -6 % | 0.75 |
| root flap 3 MNm | 68.77 / 73.03 | -6 % (-8 to -2) | 14.20 / 15.79 | 42.50 / 42.51 | -3 % | 0.78 |
| root flap MNm | 69.02 / 72.53 | -5 % (-10 to -2) | 15.65 / 14.21 | 42.44 / 42.45 | -2 % | 0.79 |
| tower top m | 1.05 / 1.02 | +3 % (+1 to +5) | -0.00 / -0.04 | 0.51 / 0.52 | -4 % | 0.78 |
| root edge MNm | 32.08 / 33.35 | -4 % (-8 to +2) | -19.94 / -20.37 | 5.85 / 6.11 | +1 % | 0.89 |
| root edge 3 MNm | 31.86 / 32.61 | -2 % (-6 to +0) | -20.17 / -19.76 | 6.01 / 6.27 | +1 % | 0.89 |
| root edge 2 MNm | 32.67 / 32.71 | -0 % (-1 to +1) | -20.59 / -19.73 | 5.98 / 6.20 | +1 % | 0.89 |

## Turbulent wind of 12 m/s and waves. Blades that bend and twist (BeamDyn), OpenFAST with a wake that takes time to answer

1 seed, 600 s each after the start. Hub wind together 1.0000, water together 1.0000 (1 is the same). Mean over the seeds; peaks with the range of the miss.

| worst first | highest, core / OpenFAST | miss | lowest | mean | spread | follow each other |
|---|---|---|---|---|---|---|
| pitch deg | 8.59 / 4.74 | +81 % | -0.00 / 0.00 | 4.40 / 0.10 | +246 % | 0.35 |
| power MW | 15.92 / 15.99 | -0 % | 12.84 / 5.40 | 14.95 / 9.98 | -80 % | 0.45 |
| rpm | 8.02 / 8.06 | -0 % | 7.09 / 5.07 | 7.55 / 6.53 | -72 % | 0.58 |
| tip twist deg | -3.20 / -0.99 | -17 % | -6.00 / -7.20 | -4.22 / -3.09 | -63 % | 0.11 |
| tip out of plane m | 17.13 / 15.54 | +10 % | 2.57 / 2.77 | 10.09 / 9.66 | +48 % | -0.11 |
| sea bed sideways MNm | 78.53 / 120.40 | -35 % | -22.54 / -69.22 | 29.21 / 20.66 | -39 % | -0.20 |
| tower base sideways MNm | 56.10 / 62.54 | -10 % | -1.28 / -31.51 | 27.44 / 19.73 | -22 % | -0.29 |
| root flap MNm | 66.53 / 72.37 | -8 % | 13.37 / 14.75 | 42.62 / 41.49 | +20 % | -0.27 |
| tower top sideways m | -0.05 / 0.10 | -1 % | -0.32 / -0.33 | -0.19 / -0.14 | -20 % | -0.28 |
| sea bed MNm | 425.72 / 480.35 | -11 % | 58.93 / -49.20 | 220.18 / 217.36 | -18 % | -0.22 |
| root flap 3 MNm | 67.37 / 72.76 | -7 % | 10.70 / 15.16 | 42.68 / 41.36 | +18 % | -0.24 |
| root flap 2 MNm | 66.91 / 75.14 | -11 % | 11.71 / 10.37 | 42.65 / 41.48 | +16 % | -0.25 |
| tower base MNm | 268.25 / 298.73 | -10 % | 55.42 / -9.98 | 143.43 / 140.08 | -15 % | -0.40 |
| tower top m | 1.12 / 1.27 | -12 % | 0.07 / -0.24 | 0.52 / 0.49 | -14 % | -0.37 |
| root edge MNm | 31.90 / 28.81 | +11 % | -19.33 / -19.72 | 5.85 / 4.73 | +2 % | 0.01 |
| root edge 2 MNm | 32.03 / 29.76 | +8 % | -19.00 / -19.51 | 5.97 / 4.80 | +1 % | 0.01 |
| root edge 3 MNm | 31.64 / 30.92 | +2 % | -20.25 / -19.30 | 6.02 / 4.62 | +2 % | 0.01 |

## Turbulent wind of 12 m/s and waves. Blades that cannot twist (ElastoDyn), OpenFAST with a wake that takes time to answer

3 seeds, 600 s each after the start. Hub wind together 1.0000, water together 1.0000 (1 is the same). Mean over the seeds; peaks with the range of the miss.

| worst first | highest, core / OpenFAST | miss | lowest | mean | spread | follow each other |
|---|---|---|---|---|---|---|
| sea bed sideways MNm | 83.30 / 129.48 | -36 % (-41 to -33) | -27.46 / -84.96 | 29.11 / 26.97 | -41 % | -0.15 |
| tower base sideways MNm | 58.29 / 70.73 | -17 % (-24 to -10) | -5.12 / -26.28 | 27.45 / 25.83 | -34 % | -0.31 |
| tower top sideways m | -0.03 / 0.05 | -11 % (-18 to -6) | -0.34 / -0.38 | -0.19 / -0.18 | -33 % | -0.32 |
| pitch deg | 10.48 / 10.57 | -1 % (-2 to -1) | 1.26 / 0.88 | 6.59 / 6.45 | -8 % | 0.99 |
| power MW | 16.00 / 16.08 | -0 % (-1 to -0) | 13.89 / 13.71 | 15.00 / 15.00 | -6 % | 0.96 |
| rpm | 8.06 / 8.10 | -0 % (-1 to -0) | 7.16 / 7.09 | 7.56 / 7.56 | -5 % | 0.96 |
| tower top m | 1.10 / 1.05 | +4 % (+1 to +11) | 0.07 / 0.09 | 0.50 / 0.49 | +2 % | 0.95 |
| tower base MNm | 261.70 / 253.26 | +3 % (+0 to +9) | 52.09 / 53.33 | 139.46 / 139.57 | +1 % | 0.94 |
| root flap 3 MNm | 73.87 / 72.32 | +2 % (-2 to +6) | 16.58 / 16.41 | 43.80 / 43.19 | +3 % | 0.98 |
| root flap MNm | 73.81 / 72.15 | +2 % (+2 to +3) | 16.39 / 16.66 | 43.77 / 43.17 | +3 % | 0.98 |
| root flap 2 MNm | 73.28 / 71.37 | +3 % (-1 to +7) | 16.91 / 17.01 | 43.84 / 43.25 | +3 % | 0.98 |
| sea bed MNm | 402.37 / 406.60 | -1 % (-7 to +4) | 59.03 / 63.08 | 215.13 / 215.86 | -1 % | 0.93 |
| root edge MNm | 31.04 / 31.30 | -1 % (-3 to +2) | -18.90 / -18.60 | 5.87 / 6.07 | +0 % | 1.00 |
| tip out of plane m | 20.20 / 20.24 | -0 % (-2 to +1) | 3.06 / 3.23 | 10.84 / 10.87 | +1 % | 0.98 |
| root edge 2 MNm | 31.38 / 31.31 | +0 % (-5 to +6) | -18.96 / -18.36 | 6.03 / 6.22 | +0 % | 1.00 |
| root edge 3 MNm | 31.13 / 31.21 | -0 % (-2 to +1) | -18.73 / -18.41 | 6.00 / 6.18 | +0 % | 1.00 |

## Turbulent wind of 12 m/s and waves. Blades that cannot twist (ElastoDyn), OpenFAST with a wake that answers at once

1 seed, 600 s each after the start. Hub wind together 1.0000, water together 1.0000 (1 is the same). Mean over the seeds; peaks with the range of the miss.

| worst first | highest, core / OpenFAST | miss | lowest | mean | spread | follow each other |
|---|---|---|---|---|---|---|
| power MW | 15.98 / 16.80 | -5 % | 13.08 / 11.88 | 14.97 / 14.92 | -39 % | 0.81 |
| sea bed sideways MNm | 80.82 / 127.55 | -37 % | -22.31 / -99.73 | 29.19 / 27.05 | -35 % | -0.44 |
| rpm | 8.05 / 8.47 | -5 % | 7.07 / 6.84 | 7.55 / 7.55 | -28 % | 0.89 |
| tower base sideways MNm | 59.00 / 69.01 | -15 % | -2.74 / -37.54 | 27.47 / 25.82 | -25 % | -0.51 |
| pitch deg | 10.78 / 10.99 | -2 % | 0.13 / 0.00 | 6.51 / 6.15 | -23 % | 0.96 |
| tower top sideways m | -0.04 / 0.09 | -4 % | -0.35 / -0.36 | -0.19 / -0.18 | -23 % | -0.50 |
| tower base MNm | 279.04 / 288.86 | -3 % | 56.94 / 35.48 | 140.31 / 143.81 | -18 % | 0.84 |
| tower top m | 1.19 / 1.21 | -1 % | 0.09 / -0.02 | 0.50 / 0.51 | -16 % | 0.85 |
| sea bed MNm | 428.45 / 446.82 | -4 % | 77.03 / 56.50 | 216.09 / 221.56 | -16 % | 0.75 |
| root edge 2 MNm | 31.54 / 29.34 | +8 % | -18.47 / -17.28 | 6.03 / 6.19 | +1 % | 0.96 |
| tip out of plane m | 20.46 / 21.12 | -3 % | 3.23 / 3.56 | 10.98 / 11.24 | -7 % | 0.92 |
| root flap 2 MNm | 76.22 / 72.54 | +5 % | 13.07 / 16.27 | 44.04 / 44.13 | -2 % | 0.87 |
| root edge MNm | 30.69 / 29.70 | +3 % | -18.51 / -17.98 | 5.87 / 6.04 | +1 % | 0.96 |
| root edge 3 MNm | 31.12 / 30.33 | +3 % | -18.46 / -17.41 | 6.00 / 6.18 | +1 % | 0.96 |
| root flap 3 MNm | 77.17 / 78.07 | -1 % | 11.71 / 15.29 | 44.00 / 44.10 | -2 % | 0.87 |
| root flap MNm | 73.06 / 73.85 | -1 % | 12.06 / 16.19 | 43.98 / 44.09 | -2 % | 0.87 |

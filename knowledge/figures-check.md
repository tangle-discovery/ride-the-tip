# The figures we started from, checked

| We first said | What the sources give | Verdict |
|---|---|---|
| Rotor 240 m across | 240 is the name-plate figure. The deck spreadsheet has 241.35 m. The project's FAQ gives the precise value as 242.24 m, with a 7.94 m hub and blades of 117.15 m measured along the curve | Fine in speech. Model the deck, and do not print 240 beside a dimension |
| Tower 150 m high | 150 m is the hub height above the sea. The tower top is at 144.386 m and its base flange at 15 m, so the tower itself is about 129.4 m | **Wrong as written.** Say "the hub stands 150 m above the sea" |
| Tip at 300 km/h | The design limit is 95 m/s, which is 342 km/h | **Low.** 300 km/h is reached at about 6.6 rpm, below rated |
| One turn in 8 s | 7.518 rpm in the performance table is 7.98 s; 7.56 rpm is 7.94 s | Right, at rated wind and above. At the 5 rpm minimum a turn takes 12 s |

Sources: IEA-15-240-RWT repository at commit 28ae083 (`Documentation/IEA-15-240-RWT_tabular.xlsx`, `ReleaseNotes.md`); https://github.com/IEAWindSystems/IEA-15-240-RWT/wiki/Frequently-Asked-Questions-(FAQ), "What is the precise rotor diameter?".

Arithmetic: 95 x 3.6 = 342. 300 km/h = 83.3 m/s; 83.3 / 120.7 m = 0.690 rad/s = 6.6 rpm. 60 / 7.518 = 7.98. 144.386 - 15 = 129.386.

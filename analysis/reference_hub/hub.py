"""Where the mass of the published hub of the 15 MW reference turbine comes from: repeats the sum of its sizing tool (WISDEM, drivetrainse/hub.py, classes FindMaxTorque and HubShell) with the published inputs.
python hub.py       a second; exits with 1 if the published mass does not come back within 1 %"""
import math, sys
D, RHO, FY, SCF, GAMMA = 7.94, 7200., 265e6, 3.0, 2.0                  # WT_Ontology/IEA-15-240-RWT.yaml: hub diameter, cast iron, hub_stress_concentration; gamma: default of HubShell
OD, ID, TF = .6 * D, .8 * .6 * D, 6.                                    # flange_OD2hub_D, flange_ID2OD, flange_t2shell_t
INERTIA, RPM, STOP = 348952878.9, 7.56, 5.0                             # IEA-15-240-RWT_tabular.xlsx: Blades, MoI_xx; largest speed; stop_time: default of FindMaxTorque
SHELL_T, BLADE_FLAP, ROOT_R = 21440.50, 85.9e6, 2.6                     # published hub mass [kg]; largest flap moment of a blade root in analysis/loads, without factor; radius of the blade root
def sphere(M):
    """wall that keeps the twist M under yield / (concentration x factor)"""
    s = FY / (SCF * GAMMA); t = (D - (D**4 - 32 / math.pi * M * D / 2 / s)**.25) / 2; v = 4 / 3 * math.pi * ((D / 2)**3 - (D / 2 - t)**3) + math.pi * TF * t * ((OD / 2)**2 - (ID / 2)**2); return t, v * RHO
if __name__ == '__main__':
    M = INERTIA * RPM * math.pi / 30 / STOP; t, m = sphere(M); print(f'twist of the emergency stop {M/1e6:.2f} MN m -> wall {t*1e3:.2f} mm -> {m/1e3:.2f} t; published {SHELL_T/1e3:.2f} t, {m/SHELL_T-1:+.1%}')
    s = 1.35 * BLADE_FLAP / (math.pi * ROOT_R**2 * t); b = .2 * 169e9 * t / (D / 2); print(f'the same wall under the largest flap moment of one blade x 1.35, plain stress round the blade root: {s/1e6:.0f} MPa; yield {FY/1e6:.0f}; a sphere this thin buckles near {b/1e6:.0f} (0.2 E t / R, from memory)'); sys.exit(abs(m / SHELL_T - 1) > .01)

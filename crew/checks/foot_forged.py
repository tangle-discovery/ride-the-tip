"""The foot of the stator as one forging with the end of the inner tube: true radius in the corner, weld out in the tube. The sum is foot_hold.py.     crew/checks/lock_hold.sh forged     on the farm, never here"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import foot_hold
if __name__ == '__main__': [foot_hold.main(*a) for a in ((0., 60., 40., 2105., 60.), (0., 60., 40., 2105.))]

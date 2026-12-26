# Checks the builders wrote for one subsystem

Small scripts, kept as they were used; they read the built meshes in `~/scratch/crew/mod` and must be pointed elsewhere on another computer.

- `hub_all.py` cuts neighbours inside the hub against each other and lists shared volume. `hub_float3.py` finds pieces that hang free. `hub_join.py`, `hub_gap.py` measure the joints with shaft, blade and drum.
- `over.py` (blade) overlaps, `poke.py` parts outside the skin, `openedge.py` meshes that are not closed.
- `turning.py` turns the rotor a whole turn past everything that stands. `passage.py` pushes a person, a stretcher and a pitch gearbox from the nacelle into the hub, with a blade straight down (`turn=60`).

The check for everybody is `crew/clash.py`.
- `mesh_volume.py`: the exact volume of every solid against the volume of the mesh that is weighed.
- `one_commit.sh`, `clean_clone.sh`: a repository of one commit with a new history, cloned into an empty folder with an empty home on another computer; `make.sh` from start to end there, then every check.

# one.sh BATCH CPUS HOURS NAME...   several meshes in one farm job, each started from the one before on the farm itself; home come only forces, sections, surface values, logs (no meshes, no fields)
. ~/scratch/flow/pack.sh; B=$1 C=$2 H=$3; shift 3; J=$B-$1; pack $J; G=(); for n in "$@"; do G+=("fres/$B/$n.json" "fres/$B/$n.skin.npz" "fres/$B/$n.status.txt" "frun/$B/$n/log*" "frun/$B/$n/*.json" "frun/$B/$n/postProcessing/forces/**"); done
~/shop/bin/farm run $J --cpus $C --hours $H --send $J --get "${G[@]}" -- bash $J/flow/farm_job.sh $B "$@"

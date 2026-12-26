. ~/scratch/strength/lib.sh
while true; do f=$(ls ~/scratch/strength/queue | head -1); [ -z "$f" ] && { sleep 5; continue; }; echo "=== $f $(date +%T)"; . ~/scratch/strength/queue/$f; mv ~/scratch/strength/queue/$f ~/scratch/strength/ran/; done

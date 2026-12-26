# pack JOB : own copy of scripts and data for one farm job, in ~/scratch/flow/send/JOB
pack() { S=$HOME/scratch/flow/send; mkdir -p $S/$1/data/measured; cp -r $HOME/machine/flow $S/$1/; rm -rf $S/$1/flow/results $S/$1/flow/page; cp $HOME/machine/data/rotor_performance.json $S/$1/data/; cd $S; }

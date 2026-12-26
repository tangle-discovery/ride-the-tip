#!/bin/bash
# on the farm: develops one stored light in several ways, half size, to choose the colour by:   dev.sh IN.npy OUTDIR
. $HOME/shop/env.sh; mkdir -p $2; python - "$1" "$2" <<'P'
import sys; sys.path.insert(0, 'renders'); import numpy as np, lens
L = np.load(sys.argv[1]); h, w = L.shape[:2]; L = L[:h//4*4, :w//4*4].reshape(h//4, 4, w//4, 4, 3).astype(np.float32).mean((1, 3))
for n, k in dict(a=dict(ev=-.3, wb=(.935, .995, 1.12), sat=1.45, contrast=1.55), b=dict(ev=-.45, wb=(.90, 1., 1.20), sat=1.45, contrast=1.5), c=dict(ev=-.55, wb=(.87, 1.01, 1.26), sat=1.35, contrast=1.55), d=dict(ev=-.45, wb=(.86, 1.02, 1.30), sat=1.5, contrast=1.45)).items(): lens.save(lens.develop(L, **k), f'{sys.argv[2]}/{n}.png')
P

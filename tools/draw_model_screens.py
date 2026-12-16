#!/usr/bin/env python3
"""Illustrate verified reference-model states, not RTL screenshots."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from reference_model import SoCModel
p=SoCModel(ROOT/'build/pong.rom.hex',ROOT/'build/pong.ram.hex',tick_div=500)
snap=[]
for i in range(12000):
    p.step()
    if i in (2600,7000,11500):
        snap.append((p.matrix.copy(),p.score.copy()))
fig, axs=plt.subplots(1,3,figsize=(10,3.8))
for j,(ax,(matrix,score)) in enumerate(zip(axs,snap)):
    a=np.array([[(row>>x)&1 for x in range(8)] for row in matrix])
    ax.imshow(a,cmap='Greens',vmin=0,vmax=1)
    ax.set_xticks(range(8)); ax.set_yticks(range(8))
    ax.tick_params(labelsize=8)
    ax.grid(which='major',color='#cccccc',linewidth=.6)
    ax.set_title(f'State {j+1}  |  {score[0]}:{score[1]}',fontsize=11)
fig.suptitle('Pong: reference ISA model (not RTL simulation)',fontsize=12)
fig.tight_layout()
fig.savefig(ROOT/'docs'/'model_pong_frames.png',dpi=180)
plt.close(fig)

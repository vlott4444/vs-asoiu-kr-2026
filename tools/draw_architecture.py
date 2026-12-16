#!/usr/bin/env python3
"""Reproducible architecture drawing. Generates PNG and SVG for the report."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parents[1] / 'docs'
OUT.mkdir(exist_ok=True)
fig, ax = plt.subplots(figsize=(13, 8))
ax.set_xlim(0, 13)
ax.set_ylim(0, 8)
ax.set_axis_off()
fig.set_facecolor('#ffffff')

def block(x,y,w,h,title,sub='',fill='#ecf3f8'):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.07',
                               linewidth=1.5,edgecolor='#1d425a',facecolor=fill))
    ax.text(x+w/2,y+h*.63,title,ha='center',va='center',fontsize=11,fontweight='bold',color='#122c3d')
    if sub:
        ax.text(x+w/2,y+h*.24,sub,ha='center',va='center',fontsize=9,color='#234f67')

def arrow(a,b,label=None):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=12,
                                lw=1.7,color='#3a627b',connectionstyle='arc3,rad=0'))
    if label:
        ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+0.12,label,fontsize=8,
                color='#35596b',ha='center')

ax.text(6.5,7.58,'SoC, вариант 15: 16-битное процессорное ядро',
        fontsize=19,fontweight='bold',ha='center',color='#102b3c')
ax.add_patch(FancyBboxPatch((0.3,1.3),7.8,5.75,boxstyle='round,pad=0.12',
                            linewidth=2,edgecolor='#34546b',facecolor='#f6fafc'))
ax.text(0.65,6.65,'CPU_Core',fontsize=14,fontweight='bold',color='#17354b')
block(.65,5.3,1.65,.85,'Program','Counter')
block(3.0,5.3,1.85,.85,'Control Unit','FETCH / EXEC')
block(5.5,5.3,2.1,.85,'Instruction','Register')
block(.65,3.55,2.0,.95,'Register File','8 × 16 bit')
block(3.35,3.55,2.0,.95,'ALU','ADD / SUB / logic')
block(5.95,3.55,1.85,.95,'Collision Chk','|y−p| ≤ 1')
block(3.35,1.77,2.1,.75,'Bus Interface','LW / SW / MMIO')
arrow((2.3,5.72),(3.0,5.72))
arrow((4.85,5.72),(5.5,5.72))
arrow((1.7,5.3),(1.7,4.5))
arrow((2.65,3.96),(3.35,3.96))
arrow((5.35,3.96),(5.95,3.96))
arrow((4.37,3.55),(4.37,2.52))
arrow((4.3,5.3),(4.3,4.5))
block(8.9,5.45,3.3,1.06,'Memory_Top','ROM 1024 × 16  |  RAM 256 × 16','#e8f4ec')
block(8.9,3.45,3.3,1.12,'MMIO Decoder','buttons / ACK / TICK','#fff5e3')
block(8.9,1.45,1.42,.97,'LED 8 × 8','Pong','#f6eafa')
block(10.73,1.45,1.47,.97,'Lift','4 floors','#f6eafa')
arrow((8.1,5.85),(8.9,5.85),'instruction')
arrow((8.1,3.99),(8.9,3.99),'MMIO')
arrow((10.52,5.45),(10.52,4.57))
arrow((9.6,3.45),(9.6,2.42))
arrow((11.48,3.45),(11.48,2.42))
arrow((5.45,2.15),(8.9,4.03),'data / address')
ax.text(6.3,.55,'Синхронный FSM; нет конвейера и кэша. Весь игровой алгоритм выполняется прошивкой.',
        fontsize=10,ha='center',color='#566c7b')
fig.tight_layout()
fig.savefig(OUT/'architecture.png',dpi=180,bbox_inches='tight',facecolor='white')
fig.savefig(OUT/'architecture.svg',bbox_inches='tight',facecolor='white')
plt.close(fig)

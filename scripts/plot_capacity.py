"""Draw the two supplementary static figures from saved analytical results."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports'
d = json.loads((OUT / 'capacity_analysis.json').read_text())
groups = d['grouped']
figdir = OUT / 'figures'
figdir.mkdir(exist_ok=True)
ink, muted, grid = '#162e35', '#495f64', '#dce4e2'
blue, orange = '#176979', '#aa482c'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':ink,
                     'axes.labelcolor':ink,'xtick.color':muted,'ytick.color':muted,
                     'axes.edgecolor':grid, 'savefig.facecolor':'white'})

def style(ax):
    ax.spines[['top','right','left']].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)

def title(fig, head, sub):
    fig.text(.07,.94,head,ha='left',va='top',fontsize=19,fontweight='bold')
    fig.text(.07,.863,sub,ha='left',va='top',fontsize=11,color=muted)

fig, ax = plt.subplots(figsize=(9,5.9))
fig.subplots_adjust(left=.21,right=.94,bottom=.29,top=.74)
title(fig,'Which areas have fewer recorded tree spaces?',
      'Candidate spaces per 10,000 residents, pooling 179 NYC statistical areas by heat vulnerability')
first=[x['pooled'] for x in groups['original']]
second=[x['pooled'] for x in groups['fallback']]
levels=['1   Lowest','2','3','4','5   Highest']
for i,(a,b) in enumerate(zip(first,second)):
    ax.plot([a,b],[i,i],color='#bac8c7',lw=2.6,zorder=1)
    ax.scatter(a,i,s=82,color=blue,zorder=3); ax.scatter(b,i,s=88,color=orange,marker='D',zorder=3)
    ax.annotate(f'{a:.1f}',(a,i),(-9,0),textcoords='offset points',ha='right',va='center',color=blue,fontweight='bold')
    ax.annotate(f'{b:.1f}',(b,i),(9,0),textcoords='offset points',ha='left',va='center',color=orange,fontweight='bold')
ax.set(yticks=range(5),yticklabels=levels,ylim=(4.6,-.6),xlim=(0,195),xticks=range(0,201,40),xlabel='Recorded candidate spaces per 10,000 residents')
ax.set_ylabel('Heat vulnerability level',labelpad=13); ax.grid(axis='x',color=grid); style(ax)
handles=[Line2D([],[],ls='',marker='o',color=blue,label='Original tree coordinates'),Line2D([],[],ls='',marker='D',color=orange,label='With latitude and longitude for unmatched points')]
fig.legend(handles=handles,loc='lower left',bbox_to_anchor=(.06,.097),ncol=2,frameon=False,fontsize=10,handletextpad=.35,columnspacing=1.5)
fig.text(.07,.047,'Sources: NYC Parks (Oct 2026 inventory), NYC Health HVI, 2020 Census population via CDC PLACES.\nIncludes spaces with unspecified management. Availability requires site verification.',fontsize=9,color=muted)
fig.savefig(figdir/'registered-capacity.png',dpi=180);plt.close(fig)

fig,ax=plt.subplots(figsize=(9,5.9))
fig.subplots_adjust(left=.265,right=.95,top=.72,bottom=.29)
title(fig,'Where would 1,000 planting slots go?',
      'Simulated allocation to the 37 areas with the highest heat vulnerability (level 5 of 5)')
schemes=['population','capacity','priority']; names=['By population','By candidate spaces','Highest vulnerability first']
y=np.arange(3); height=.26
for name,color,dy in [('original',blue,-.16),('dpr_only',orange,.16)]:
    vals=[next(s for s in d['scenarios'] if s['basis']==name and s['rule']==t and s['slots']==1000)['by_hvi'][4] for t in schemes]
    ax.barh(y+dy,vals,height,color=color)
    for i,v in enumerate(vals):
        ax.text(v-10 if v>=955 else v+9,i+dy,f'{v:,}',ha='right' if v>=955 else 'left',va='center',color='white' if v>=955 else color,fontsize=10,fontweight='bold')
ax.set(yticks=y,yticklabels=names,ylim=(2.5,-.5),xlim=(0,1020),xticks=range(0,1001,200),xlabel='Slots allocated to level 5 areas');ax.grid(axis='x',color=grid);style(ax)
handles=[Line2D([],[],color=blue,lw=7,label='Parks management or unknown'),Line2D([],[],color=orange,lw=7,label='Confirmed Parks management only')]
fig.legend(handles=handles,loc='lower left',bbox_to_anchor=(.06,.097),ncol=2,frameon=False,fontsize=10,handlelength=1.2,columnspacing=2)
fig.text(.07,.047,'Original tree coordinates. Each recorded candidate space can receive at most one slot.\nWithin each priority level, slots are apportioned by population. Sources are listed in the analysis report.',fontsize=9,color=muted)
fig.savefig(figdir/'allocation-rules.png',dpi=180);plt.close(fig)

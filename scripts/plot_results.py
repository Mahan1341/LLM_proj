"""Regenerate report figures from the recorded metrics (optional matplotlib)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
m=json.loads((ROOT/'reports/final_metrics.json').read_text());dest=ROOT/'reports/figures';dest.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','axes.labelcolor':'#253746','xtick.color':'#253746','ytick.color':'#253746','text.color':'#253746','figure.facecolor':'white','axes.facecolor':'white'})
colors=['#64748b','#0e7490']
def grouped(name,title,labels,values,series,foot):
    fig,ax=plt.subplots(figsize=(9,4.7));x=np.arange(len(labels));w=.34 if len(series)==2 else .24
    for i,(label,v) in enumerate(zip(series,values)):
        bars=ax.bar(x+(i-(len(series)-1)/2)*w,v,w*.9,label=label,color=colors[i] if i<2 else '#d97706',zorder=3)
        ax.bar_label(bars,labels=[f'{a:.1f}%' for a in v],padding=4,fontsize=9)
    ax.set_ylim(0,115);ax.set_yticks([0,20,40,60,80,100],labels=['0%','20%','40%','60%','80%','100%']);ax.set_xticks(x,labels);ax.grid(axis='y',alpha=.18,zorder=0);ax.set_title(title,loc='left',pad=18);ax.legend(loc='upper right',frameon=False,ncols=len(series));fig.text(.1,.035,foot,fontsize=8,color='#526477');fig.tight_layout(rect=(0,.07,1,1));fig.savefig(dest/name,dpi=180,bbox_inches='tight');plt.close(fig)
keys=['accuracy','precision','recall','f1']
grouped('overall.png','Raw predictions: overall quality',['Verdict accuracy','Evidence precision','Evidence recall','Evidence F1'],[[100*m['original']['all'][s][k] for k in keys] for s in ['baseline','agent_v2']],['Baseline','Agent v2'],'12 claims; evidence metrics are micro-averaged. Reference: reported team agreement.')
grouped('splits.png','Verdict accuracy and evidence F1 by paper',['P49 accuracy','P49 evidence F1','P50 accuracy','P50 evidence F1'],[[100*m['original'][g][s][k] for g in ['P49','hua2025'] for k in ['accuracy','f1']] for s in ['baseline','agent_v2']],['Baseline','Agent v2'],'Six claims per paper. P49: development; P50: holdout for common v2.')
grouped('robustness.png','Robustness: verdicts and evidence',['Verdict stability','Exact evidence set','Evidence Jaccard','Accuracy after'],[[100*m['robustness'][s][k] for k in ['verdict_stability','evidence_exact_rate','mean_evidence_jaccard']]+[100*m['robustness'][s]['after']['accuracy']] for s in ['claim_paraphrase','article_format']],['Paraphrase','Formatting'],'Eight paired claims per transformation. Original accuracy: 62.5% for both.')

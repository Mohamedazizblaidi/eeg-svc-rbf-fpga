"""Called by 04_reports.tcl from inside Vivado TCL. No terminal needed.
Draws hardware figures from hw/reports/hardware_summary.csv.
Research flag, never a diagnosis, not a medical device.
"""
import os, sys
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

csv_path=sys.argv[1]; out=sys.argv[2]
os.makedirs(out,exist_ok=True)
df=pd.read_csv(csv_path)
for c in df.columns[2:]:
    df[c]=pd.to_numeric(df[c],errors='coerce')

def save(fig,name):
    fig.tight_layout()
    fig.savefig(os.path.join(out,name+'.png'),dpi=140,bbox_inches='tight')
    fig.savefig(os.path.join(out,name+'.pdf'),bbox_inches='tight')
    plt.close(fig)

for col,label in [('LUT','LUTs'),('FF','Flip-flops'),('BRAM36','BRAM36'),('DSP','DSP48')]:
    fig,ax=plt.subplots(figsize=(7,4))
    ax.bar(df.N_LANES.astype(str),df[col],color='#2b6cb0')
    ax.set_xlabel('N_LANES'); ax.set_ylabel(label)
    ax.set_title(f'{label} vs parallel lanes (real Vivado utilization)')
    save(fig,'hw_'+col.lower())

fig,ax=plt.subplots(figsize=(7,4))
ax.plot(df.N_LANES,df.Fmax_MHz,'o-',color='#dd6b20')
ax.axhline(100,color='r',ls='--',label='100 MHz target')
ax.set_xlabel('N_LANES'); ax.set_ylabel('Fmax (MHz, from WNS)')
ax.set_title('Timing vs parallel lanes'); ax.legend()
save(fig,'hw_fmax')

fig,ax=plt.subplots(figsize=(7,4))
ax.bar(df.N_LANES.astype(str),df.Power_W,color='#38a169')
ax.set_xlabel('N_LANES'); ax.set_ylabel('Total power (W)')
ax.set_title('Power vs parallel lanes (real Vivado report)')
save(fig,'hw_power')
print('hardware figures written to',out)

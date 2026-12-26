import re,sys,numpy as np,glob
t=open(sys.argv[1]+'/log.simple',errors='replace').read(); step=int(sys.argv[2])
R={}
for b in re.split(r'\nTime = ',t)[1:]:
    n=int(re.match(r'\d+',b)[0]); d={}
    for f,v in re.findall(r'Solving for (\w+), Initial residual = (\S+),',b): d.setdefault(f,float(v))
    c=re.search(r'sum local = (\S+),',b); d['cont']=float(c[1]) if c else 0; R[n]=d
F={}
for q in('moment','force'):
    for f in sorted(glob.glob(sys.argv[1]+f'/postProcessing/forces/*/{q}.dat'),key=lambda f:float(f.split('/')[-2])):
        for l in open(f):
            if l[0]!='#': v=re.sub(r'[()]',' ',l).split(); F.setdefault(float(v[0]),{})[q]=float(v[1])
print('time  Ux Uy Uz p k omega cont | moment force')
for n in sorted(R):
    if n%step==0 or n==max(R): d=R[n]; print(n,*('%.2g'%d.get(k,0) for k in('Ux','Uy','Uz','p','k','omega','cont')),'|',*('%.5g'%F.get(n,{}).get(k,0) for k in('moment','force')))

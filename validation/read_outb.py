"""Read an OpenFAST binary output file (formats 1, 2 and 4 of ReadFASTbinary)."""
import struct,numpy as np
def read(path):
    b=open(path,'rb').read(); p=0
    def u(f):
        nonlocal p; v=struct.unpack_from('<'+f,b,p); p+=struct.calcsize('<'+f); return v if len(v)>1 else v[0]
    fid=u('h'); L=u('h') if fid==4 else 10; nc,nt=u('i'),u('i')
    if fid==1: tscl,toff=u('d'),u('d')
    else: t0,dt=u('d'),u('d')
    if fid!=3: scl=np.frombuffer(b,'<f4',nc,p); p+=4*nc; off=np.frombuffer(b,'<f4',nc,p); p+=4*nc
    ld=u('i'); p+=ld
    names=[b[p+i*L:p+(i+1)*L].decode().strip() for i in range(nc+1)]; p+=2*L*(nc+1)
    if fid==1: t=(np.frombuffer(b,'<i4',nt,p)-toff)/tscl; p+=4*nt
    else: t=t0+dt*np.arange(nt)
    d=np.frombuffer(b,'<i2',nc*nt,p).reshape(nt,nc)
    return {'Time':t,**{n:(d[:,i]-off[i])/scl[i] for i,n in enumerate(names[1:])}}

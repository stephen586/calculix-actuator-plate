"""Independent Ritz plate calculation, N and mm. Uses no FE mesh or responses."""
from numpy.polynomial.legendre import leggauss,legvander,legder,legval
import numpy as np
import math
pads=dict(RN=(15,-20),RP=(15,20),FN=(55,-20),FP=(55,20))

def estimate(t,c,nx=14,ny=8):
    # Modal displacements at z relative to the mid-surface are u+z*a, v+z*b, w.
    E,nu=210000.,.3
    C=E/(1-nu**2)*np.array([[1,nu,0],[nu,1,0],[0,0,(1-nu)/2]])
    def basis(x,y):
        X=(x-95)/95
        Y=y/40
        U,V=legvander(X,nx),legvander(Y,ny)
        dU=legval(X,legder(np.eye(nx+1))).T/95
        dV=legval(Y,legder(np.eye(ny+1))).T/40
        def pair(A,B):return (A[:,:,None]*B[:,None,:]).reshape(len(x),-1)
        return pair(U,V),pair(dU,V),pair(U,dV)
    def quad(cx,cy,rx,ry):
        x,wx=leggauss(nx+1)
        y,wy=leggauss(ny+1)
        return (*basis(cx+rx*np.repeat(x,len(y)),cy+ry*np.tile(y,len(x))),rx*ry*np.outer(wx,wy).ravel())
    P,X,Y,W=quad(95,0,95,40)
    z=np.zeros_like(P)
    H=np.hstack
    def strain(x,y):
        o=np.zeros_like(x)
        return [H([x,o]),H([o,y]),H([y,x])]
    def layer(M,h):
        o=np.zeros_like(M)
        return [H([M,o,o,M*h,o]),H([o,M,o,o,M*h]),H([o,o,M,o,o])]
    B=strain(X,Y)
    K=sum(C[i,j]*(B[i].T@(W[:,None]*B[j])) for i in range(3) for j in range(3))
    dof=P.shape[1]
    hess=np.zeros((5*dof,5*dof))
    hess[:2*dof,:2*dof]=K*t
    hess[-2*dof:,-2*dof:]=K*t**3/12
    for D in (H([z,z,X,P,z]),H([z,z,Y,z,P])):
        hess+=5/6*(E/(2*(1+nu)))*t*(D.T@(W[:,None]*D))
    reaction={}
    for name,(cx,cy) in pads.items():
        M,_,_,weights=quad(cx,cy,5,10)
        reaction[name]=[]
        for k,L in zip((400,400,250),layer(M,-t/2)):
            hess+=k*(L.T@(weights[:,None]*L))
            reaction[name].append(-k*(weights@L))
    cy=20 if c=="B" else 0
    load=[300,0,-1000] if c=="B" else [0,0,-1200]
    M,_,_,weights=quad(175,cy,5,10)
    rhs=sum((f/200)*(weights@L) for f,L in zip(load,layer(M,t/2)))
    a=np.linalg.solve(hess,rhs)
    u,v,w,rx,ry=a.reshape(5,dof)
    M=basis(np.repeat(np.linspace(170,180,9),21),np.tile(np.linspace(cy-10,cy+10,21),9))[0]
    _,x,y=basis(np.repeat(np.linspace(70,150,81),81),np.tile(np.linspace(-40,40,81),81))
    peak=0.
    for height in [-t/2,t/2]:
        sx,sy,txy=C@np.stack([D@np.r_[u+height*rx,v+height*ry] for D in strain(x,y)])
        peak=max(peak,np.sqrt(sx**2+sy**2-sx*sy+3*txy**2).max())
    values={"U":float(abs(M@w).max()),"S":float(peak)}
    net=np.zeros(3)
    for name,ops in reaction.items():
        force=np.array(ops)@a
        net+=force
        shear=math.hypot(*force[:2])
        values[name+"_RZ"]=float(force[2])
        values[name+"_V"]=shear
        values[name+"_I"]=max(-float(force[2]),0)/3000+(shear/350)**2
    if np.linalg.norm(net+load)>.01:raise ArithmeticError("force balance")
    return values
if __name__=="__main__":
    import json
    print(json.dumps({f"{c}{t}":estimate(t,c) for c,t in [("A",t) for t in (8,10,12,14,16)]+[("B",14),("B",16)]},indent=2))

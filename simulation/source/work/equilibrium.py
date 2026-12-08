"""Uncalibrated cloth membrane equilibrium with net-pattern rest metrics.
Sewing is an exact shared-vertex constraint. Pressure is spatially uniform, not
a model of individual PP fibres. Quasi-static, finite strain, gravity and bend.
Units: N, mm, N*mm. Bending energy uses weighted triangle-normal hinges.
"""
from dataclasses import dataclass, asdict
import time, json, math
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from mesh_build import build_head,build_ear,weld,pins_head,ear_indices,vol
import mochi_core as m

@dataclass
class Material:
    stretch_N_per_m:float=180.
    shear_N_per_m:float=55.
    compression_ratio:float=.40
    bending_N_mm:float=.035
    areal_kg_per_m2:float=.24
    fill_kg_per_m3:float=20.
    high_strain_hardening_ratio:float=25.

class Model:
    def __init__(self,mesh,material=Material(),pins=(),support=None,origin=None):
        self.mesh=mesh;self.X0=mesh['X'].copy();self.F=mesh['F']; self.n=len(self.X0); self.mat=material
        self.R=mesh['rest'];self.idx=self.F.ravel()
        r=self.R;Dm=np.stack((r[:,1]-r[:,0],r[:,2]-r[:,0]),axis=2)
        self.area=np.abs(np.linalg.det(Dm))*.5; self.inv=np.linalg.inv(Dm)
        self.free=np.setdiff1d(np.arange(self.n),pins);self.pin=np.asarray(pins,int)
        self.origin=self.X0.mean(axis=0) if origin is None else np.asarray(origin,float)
        self.vol0=mesh['volume_mm3']
        # Lumped cloth and equivalent filling weight. Filling mass is distributed
        # approximately by rest area; no point mass or imposed rigid fill shape.
        area_v=np.bincount(self.idx,weights=np.repeat(self.area/3.,3),minlength=self.n)
        self.area_v=area_v
        self.cloth_mass=area_v*material.areal_kg_per_m2*1e-6
        self.fill_mass=area_v/area_v.sum()*self.vol0*material.fill_kg_per_m3*1e-9
        self.mass=self.cloth_mass+self.fill_mass
        self.support=support
        if support is not None:
            sd,tip,C,T,N=support
            axial=(self.X0-C)@np.asarray(N)
            self.load_nodes=np.where(axial>=.82*axial[tip].mean())[0]
        la=[];lb=[];wh=[];seam=[];seam_errors=[]
        for (a,b),edge in mesh['edges'].items():
            i,j=[v[0] for v in edge]
            tri0,tri1=self.F[i],self.F[j]
            ia,ib=np.where(tri0==a)[0][0],np.where(tri0==b)[0][0]
            ja,jb=np.where(tri1==a)[0][0],np.where(tri1==b)[0][0]
            l0=np.linalg.norm(r[i,ia]-r[i,ib]);l1=np.linalg.norm(r[j,ja]-r[j,jb])
            same=mesh['labels'][i]==mesh['labels'][j]
            if not same:seam_errors.append([float(l0),float(l1)])
            # Bending relaxed at sewn hinges (especially the root's flat fold).
            scale=1. if same else (.04 if set([mesh['labels'][i],mesh['labels'][j]])=={'C1-front','C1-back'} else .25)
            la.append(i);lb.append(j);wh.append(scale*((l0+l1)*.5)**2/max(self.area[i]+self.area[j],1e-6))
            seam.append(not same)
        self.hi=np.array(la,int);self.hj=np.array(lb,int);self.hw=np.array(wh,float)
        self.seam_edges=np.array(seam,bool)
        self.seam_lengths=np.array(seam_errors)
        self.qa=dict(vertices=self.n,triangles=len(self.F),pinned=len(self.pin),rest_area_mm2=float(self.area.sum()),
                     initial_volume_cm3=float(self.vol0/1e3),min_rest_triangle_mm2=float(self.area.min()),
                     sample_pair_max_delta_mm=float(np.abs(self.seam_lengths[:,0]-self.seam_lengths[:,1]).max()),
                     sample_pair_rel_p95_pct=float(np.percentile(np.abs(self.seam_lengths[:,0]-self.seam_lengths[:,1])/(self.seam_lengths.mean(axis=1)+1e-9),95)*100),
                     mass_g=float(self.mass.sum()*1000))
    def add_vertices(self,gradF):
        return np.stack([np.bincount(self.idx,weights=gradF[:,:,k].ravel(),minlength=self.n) for k in range(3)],axis=1)
    def metrics(self,X):
        q=X[self.F];E=np.stack([q[:,1]-q[:,0],q[:,2]-q[:,0]],axis=2)
        G=E@self.inv
        S=np.linalg.svd(G,compute_uv=False)
        e=np.max(np.abs(S-1),axis=1)*100
        stretch=np.maximum(S[:,0]-1,0)*100
        A=self.area;order=np.argsort(e);cum=np.cumsum(A[order]);p95=e[order][np.searchsorted(cum,.95*cum[-1])]
        orderS=np.argsort(stretch);cumS=np.cumsum(A[orderS]);ps=stretch[orderS][np.searchsorted(cumS,.95*cumS[-1])]
        return {'volume_cm3':float(vol(X-self.origin,self.F)/1000),'width_mm':float(np.ptp(X[:,0])),
                'height_mm':float(np.ptp(X[:,2])),'depth_mm':float(np.ptp(X[:,1])),
                'length_abs_p95_pct':float(p95),'tension_p95_pct':float(ps),
                'area_over_10_pct':float(A[e>10].sum()/A.sum()*100),
                'area_over_15_pct':float(A[e>15].sum()/A.sum()*100),'max_length_abs_pct':float(e.max()),
                'min_triangle_area_ratio':float(np.min(S[:,0]*S[:,1])),
                'mean_triangle_area_ratio':float(np.average(S[:,0]*S[:,1],weights=A))}
    def head_clearance(self,X):
        # Analytic V3.2 head implicit surface. The signed level-set is
        # converted into an approximate mm clearance near the crown.
        # The head is rigid for this separate-ear contact experiment.
        xx=X[:,0];a=np.abs(xx);sign=np.sign(xx);inw=a<=m.SHOULDER
        k=1-m.WAIST*np.cos(np.pi*a/(2*m.SHOULDER))**2
        k2mid=k*k
        dk2mid=2*k*m.WAIST*np.sin(np.pi*a/m.SHOULDER)*np.pi/(2*m.SHOULDER)*sign
        q=np.clip((a-m.SHOULDER)/m.CAP_LEN,0,1)
        k2out=1-q*q
        dk2out=np.where(a<m.HEAD_HALF,-2*q/m.CAP_LEN*sign,0.)
        k2=np.where(inw,k2mid,k2out);dk2=np.where(inw,dk2mid,dk2out)
        z=X[:,2]-m.HEAD_Z;y=X[:,1]
        factor=m.END_Z/2.
        d=factor*((y/m.END_Y)**2+(z/m.END_Z)**2-k2)
        normal=factor*np.column_stack([-dk2,2*y/m.END_Y**2,2*z/m.END_Z**2])
        return d,normal
    def energy(self,X,pressure_pa,gravity=(0,0,-9.81),root_N_mm_rad=0.,tip_force=(0,0,0),volume_target=None,bulk_pa=6000.,head_contact=True,return_components=False):
        # An orthogonal planar stretch/shear model. Reversible tensile stiffness;
        # reduced compression stiffness, finite strain hardening & collapse barrier.
        R=self.R;A=self.area;F=self.F;x=X[self.F]
        a=x[:,1]-x[:,0];b=x[:,2]-x[:,0]
        G=np.stack([a,b],axis=2)@self.inv
        g0=G[:,:,0];g1=G[:,:,1]
        l0=np.maximum(np.linalg.norm(g0,axis=1),1e-9)
        l1=np.maximum(np.linalg.norm(g1,axis=1),1e-9)
        ks=self.mat.stretch_N_per_m/1000.
        k0=np.where(l0>=1.,ks,ks*self.mat.compression_ratio)
        k1=np.where(l1>=1.,ks,ks*self.mat.compression_ratio)
        kshear=self.mat.shear_N_per_m/1000.
        shr=np.einsum('ij,ij->i',g0,g1);h0=l0-1;h1=l1-1
        hE=.5*(k0*h0*h0+k1*h1*h1+kshear*shr*shr)
        nl=ks*self.mat.high_strain_hardening_ratio
        above0=np.maximum(h0-.13,0.);above1=np.maximum(h1-.13,0.)
        hE+=.25*nl*(above0**4+above1**4)
        gg0=(k0*h0+nl*above0**3)[:,None]*g0/l0[:,None]+(kshear*shr)[:,None]*g1
        gg1=(k1*h1+nl*above1**3)[:,None]*g1/l1[:,None]+(kshear*shr)[:,None]*g0
        # area collapse barrier; does not imply genuine cloth self collision.
        n=np.cross(g0,g1);ar=np.maximum(np.linalg.norm(n,axis=1),1e-9);n/=ar[:,None]
        bad=np.minimum(ar-.25,0.)
        kbarr=ks*2
        hE+=.5*kbarr*bad*bad
        gg0+=(kbarr*bad)[:,None]*np.cross(g1,n)
        gg1+=(kbarr*bad)[:,None]*np.cross(n,g0)
        em=float(np.dot(hE,A))
        gradE=np.stack([gg0,gg1],axis=2)*A[:,None,None]
        gradE=gradE@np.swapaxes(self.inv,1,2)
        u,v=gradE[:,:,0],gradE[:,:,1]
        grad=self.add_vertices(np.stack([-u-v,u,v],axis=1))
        # weighted normal-hinge bending. Sewn seam allowance is not modeled;
        # reduced stiffness at seams lets them act as flexible hinges.
        raw=np.cross(a,b);mag=np.maximum(np.linalg.norm(raw,axis=1),1e-9);nu=raw/mag[:,None]
        ni,nj=nu[self.hi],nu[self.hj]
        dot=np.einsum('ij,ij->i',ni,nj)
        k=self.mat.bending_N_mm*self.hw
        eb=float(np.dot(k,1-dot))
        gn0=-k[:,None]*(nj-dot[:,None]*ni)/mag[self.hi,None]
        gn1=-k[:,None]*(ni-dot[:,None]*nj)/mag[self.hj,None]
        ngrad=np.stack([np.bincount(self.hi,weights=gn0[:,w],minlength=len(F))+
                       np.bincount(self.hj,weights=gn1[:,w],minlength=len(F)) for w in range(3)],axis=1)
        u=np.cross(b,ngrad);v=np.cross(ngrad,a)
        grad+=self.add_vertices(np.stack([-u-v,u,v],axis=1))
        # Uniform effective pressure (positive air-like outward force).
        xc=x-self.origin;V=float(np.einsum('ij,ij->i',xc[:,0],np.cross(xc[:,1],xc[:,2])).sum()/6)
        p=pressure_pa/1e6
        ep=-p*(V-self.vol0);dEdV=-p
        if volume_target is not None:
            delta=min(0.,V-volume_target)
            vK=bulk_pa/1e6/volume_target
            ep+=.5*vK*delta*delta;dEdV+=vK*delta
        grad+=self.add_vertices(np.stack([np.cross(xc[:,1],xc[:,2]),np.cross(xc[:,2],xc[:,0]),np.cross(xc[:,0],xc[:,1])],axis=1))*(dEdV/6)
        # distributed gravity. All head pins or actual curved ear-root line fixed.
        forces=self.mass[:,None]*np.asarray(gravity,float)
        eg=-float(np.sum((X-self.X0)*forces));grad-=forces
        er=ef=theta=contact_energy=0.
        min_head_clearance=None
        if self.support is not None:
            support,tip,C,T,N=self.support
            d=X[support].mean(axis=0)-C
            frontback=np.array([0.,1.,0.]);N=np.asarray(N)
            y=np.dot(d,frontback);z=np.dot(d,N)
            theta=float(np.arctan2(y,z));den=max(1e-8,y*y+z*z)
            if root_N_mm_rad:
                er=.5*root_N_mm_rad*theta*theta
                grad[support]+=root_N_mm_rad*theta*(z*frontback-y*N)/(den*len(support))
            force=np.asarray(tip_force,float)
            ef=-float(np.dot(X[self.load_nodes].mean(axis=0)-self.X0[self.load_nodes].mean(axis=0),force))
            grad[self.load_nodes]-=force/len(self.load_nodes)
            if head_contact:
                dist,norm=self.head_clearance(X)
                min_head_clearance=float(dist[self.free].min())
                delta=np.minimum(dist,0.);delta[self.pin]=0.
                kcontact=.025*self.area_v
                contact_energy=.5*float(np.dot(kcontact,delta*delta))
                grad+=(kcontact*delta)[:,None]*norm
        Etotal=em+eb+ep+eg+er+ef+contact_energy
        if return_components:
            return Etotal,grad,{'membrane_N_mm':em,'bend_N_mm':eb,'pressure_energy_N_mm':ep,
                'gravity_N_mm':eg,'root_bend_N_mm':er,'tip_load_N_mm':ef,'volume_cm3':V/1000,
                'effective_pressure_pa':-dEdV*1e6,'root_angle_deg':float(np.degrees(theta)), 'head_contact_N_mm':contact_energy,'min_head_clearance_proxy_mm':min_head_clearance}
        return Etotal,grad
    def verify_gradient(self,X,params,count=12):
        E,g=self.energy(X,**params)
        rng=np.random.default_rng(20261208)
        inds=rng.choice(self.free,size=min(count,len(self.free)),replace=False)
        err=[]
        for i in inds:
            j=int(rng.integers(3));h=.0001
            y=X.copy();y[i,j]+=h;ep=self.energy(y,**params)[0]
            y[i,j]-=2*h;em=self.energy(y,**params)[0]
            fd=(ep-em)/(2*h)
            err.append(abs(fd-g[i,j]))
        return float(max(err))
    def solve(self,params,initial=None,maxiter=700,label='',gtol=1e-6):
        X=self.X0.copy()
        if initial is not None:X[self.free]=initial[self.free]
        ff=self.free
        t=time.time();counter=[0]
        last=[None]
        def fun(q):
            X[ff]=q.reshape(-1,3)
            e,g=self.energy(X,**params)
            counter[0]+=1
            return e,g[ff].ravel()
        def cb(q):
            last[0]=q.copy()
        res=minimize(fun,X[ff].ravel().copy(),jac=True,method='L-BFGS-B',
                    callback=cb,options={'maxiter':maxiter,'maxcor':15,'ftol':1e-11,'gtol':gtol,'maxls':30})
        X[ff]=res.x.reshape(-1,3)
        e,g,parts=self.energy(X,return_components=True,**params)
        report={'label':label,'iterations':int(res.nit),'function_evaluations':int(res.nfev),
                'optimizer_success':bool(res.success),'optimizer_message':str(res.message),
                'gradient_rms_N':float(np.sqrt(np.mean(g[ff]**2))),'gradient_max_N':float(np.max(np.abs(g[ff]))),
                'objective_N_mm':float(e),'parameters':params,'energy':parts,'seconds':round(time.time()-t,2)}
        return X.copy(),report

def make_head(res=5.8,mat=Material()):
    mesh=weld(build_head(res=res))
    return Model(mesh,mat,pins_head(mesh),origin=(0.,0.,m.HEAD_Z))

def make_ear(res=2.0,mat=Material(),index=1):
    mesh=weld(build_ear(index,res))
    pins,support,tip,mount=ear_indices(mesh,index)
    C,T,N,_=mount
    return Model(mesh,mat,pins,(support,tip,np.asarray(C),T,N),origin=C)

def cross_section_dims(X,F,s):
    # intersect triangular surface with X=s. Dims measured from actual deformed mesh.
    v=[]
    q=X[F]
    for i,j in ((0,1),(1,2),(2,0)):
        a,b=q[:,i],q[:,j]
        inds=(a[:,0]-s)*(b[:,0]-s)<=0
        d=b[:,0]-a[:,0];safe=inds&(np.abs(d)>1e-8)
        f=(s-a[safe,0])/d[safe]
        v.extend((a[safe]+(b[safe]-a[safe])*f[:,None])[:,1:])
        exact=(np.abs(a[:,0]-s)<1e-8)&(np.abs(b[:,0]-s)<1e-8)
        if np.any(exact):v.extend(a[exact,1:]);v.extend(b[exact,1:])
    if not len(v):return (float('nan'),float('nan'))
    v=np.asarray(v)
    return (float(np.ptp(v[:,0])),float(np.ptp(v[:,1])))

def head_result(mod,X):
    result=mod.metrics(X); F=mod.F
    mid=(X[:,0].max()+X[:,0].min())/2
    width=np.ptp(X[:,0]);cs=np.linspace(mid-width*.34,mid+width*.34,35)
    hd=np.array([cross_section_dims(X,F,s) for s in cs])
    midH=cross_section_dims(X,F,mid)[1]
    ls=cs<mid-width*.15;rs=cs>mid+width*.15
    l=float(np.max(hd[ls,1]));r=float(np.max(hd[rs,1]));ch=(l+r)*.5
    result.update(center_height_mm=midH,cheek_height_left_mm=l,cheek_height_right_mm=r,
                  mean_cheek_height_mm=ch,front_waist_pct=float((ch-midH)/ch*100),
                  mean_cheek_minus_center_mm=float(ch-midH))
    return result

def ear_result(mod,X):
    r=mod.metrics(X);support,tip,C,T,N=mod.support
    d=X[tip].mean(axis=0)-C;theta=np.arctan2(d[1],np.dot(d,N))
    file=mod.mesh; fr,br=file['loc'][:2];thickness=np.linalg.norm(X[fr]-X[br],axis=1)
    r.update(tip_angle_frontback_deg=float(np.degrees(theta)),tip_y_mm=float(d[1]),
        tip_height_along_ear_axis_mm=float(np.dot(d,N)),max_matched_thickness_mm=float(thickness.max()))
    return r

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--kind',choices=['head','ear'],default='head');p.add_argument('--pressure',type=float,default=300);p.add_argument('--res',type=float,default=5.8);p.add_argument('--iters',type=int,default=600);args=p.parse_args()
    obj=make_head(args.res) if args.kind=='head' else make_ear(args.res)
    param={'pressure_pa':args.pressure}
    print('QA',obj.qa,flush=True)
    print('Gradient check',obj.verify_gradient(obj.X0+np.random.default_rng(1).normal(0,.01,obj.X0.shape),param),flush=True)
    print('initial',head_result(obj,obj.X0) if args.kind=='head' else ear_result(obj,obj.X0),flush=True)
    X,rep=obj.solve(param,maxiter=args.iters,label=args.kind)
    rep['metrics']=head_result(obj,X) if args.kind=='head' else ear_result(obj,X)
    print(json.dumps(rep,indent=2),flush=True)
    np.savez('work/test_'+args.kind+'.npz',X0=obj.X0,X=X,F=obj.F)

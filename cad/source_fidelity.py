"""Shared exported-surface fidelity measurement for one-time revisions and print registration."""
import hashlib
import numpy as np
from scipy.spatial import cKDTree
from build123d import Vertex, import_step
from geometry import bounds
from column_lower_b import GateFailure

def require(ok,message):
    if not ok:raise GateFailure(message)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def shape(p):
    s=import_step(p)
    require(len(s.solids())==1 and s.is_valid,f'one valid solid required: {p.name}')
    return s.solids()[0]
def samples(s):
    pts=[list(e.position_at(t)) for e in s.edges() for t in (0,.25,.5,.75,1)]
    edge_count=len(pts);face_count=0
    for f in s.faces():
        v,_=f.tessellate(.1)
        require(len(v)>0,'face has no surface samples')
        chosen=[v[i] for i in np.unique(np.linspace(0,len(v)-1,min(12,len(v)),dtype=int))]
        pts.extend(list(v) for v in chosen);face_count+=len(chosen)
    return np.array(pts),edge_count,face_count

def fidelity(a,b):
    va,vb=a.volume,b.volume;bb=float(np.max(abs(np.array(bounds(a))-np.array(bounds(b)))))
    require(a.is_valid and b.is_valid and len(a.solids())==len(b.solids())==1,'invalid or multi-solid body')
    require(abs(va-vb)/va<=1e-6 and bb<=1e-6 and len(a.faces())==len(b.faces()),'volume, bounds or face count differs')
    x,ne,nf=samples(a);y,_,_=samples(b)
    errors=[]
    for source,target,target_shape in [(x,y,b),(y,x,a)]:
        distances=cKDTree(target).query(source)[0]
        # A nearest surface sample is a conservative upper distance bound.
        for i in np.flatnonzero(distances>1e-5):distances[i]=target_shape.distance_to(Vertex(tuple(source[i])))
        errors.append(float(distances.max()))
    require(max(errors)<=1e-5,f'surface sample distance {errors}')
    return dict(pass_=True,volume_relative_error=abs(va-vb)/va,bounds_error_mm=bb,
        face_count=len(a.faces()),edge_samples=ne,face_samples=nf,bidirectional_surface_distance_mm=errors)


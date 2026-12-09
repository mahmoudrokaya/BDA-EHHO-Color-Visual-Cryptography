"""Four-dimensional minimization hypervolume by nested exact coordinate sweeps."""
import numpy as np
from numba import njit
@njit(cache=True)
def hv4(p,r):
 n=len(p)
 ix=np.argsort(p[:,0]);iy=np.argsort(p[:,1]);iz=np.argsort(p[:,2])
 v=0.
 for i in range(n):
  x=p[ix[i],0];nx=p[ix[i+1],0] if i+1<n else r
  if nx<=x:continue
  part=0.
  for j in range(n):
   y=p[iy[j],1];ny=p[iy[j+1],1] if j+1<n else r
   if ny<=y:continue
   area=0.;w=r
   for k in range(n):
    q=iz[k]
    if p[q,0]<=x and p[q,1]<=y and p[q,3]<w:
     area+=(w-p[q,3])*(r-p[q,2]);w=p[q,3]
   part+=(ny-y)*area
  v+=(nx-x)*part
 return v

from pathlib import Path
import numpy as np, vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
from scipy.interpolate import PchipInterpolator as PC
R=Path(__file__).resolve().parents[1]
# All flames are slices of a single smooth volumetric field. The exposed tongues share the core, not floating shells.
profiles=[
[(41.6,0,0,.16,.18),(42.8,0,.1,2.78,2.35),(45,-.2,.25,4.47,3.4),(48,-.7,.65,5.25,4.3),(50.9,-1,.95,5.24,4.65),(53.8,-1,1.38,4.42,4.18),(56.4,-.45,1.55,3.71,3.63),(59.6,.46,1.84,2.8,2.84),(62.4,1.45,1.77,1.8,1.95),(65.45,1.48,1.36,.80,.88),(68.,.05,.6,.09,.1)],
[(44,0,.1,1.,1.),(47,1.7,.9,2.7,2.65),(50.6,3.85,1.46,2.65,2.15),(53.8,4.95,2.25,1.68,1.55),(56.6,5.06,2.90,.97,.85),(59.8,5.65,1.83,.08,.09)],
[(44.1,-1.79,-.15,1.1,1.2),(47.5,-4.1,-.7,2.22,2.0),(50.4,-5.14,-.89,1.9,1.6),(52.9,-5.73,-.60,1.23,1.2),(55.9,-4.98,-.72,.63,.68),(57.2,-5.10,-1.45,.08,.08)],
[(46,.61,-1.2,1.45,1.92),(49.3,2.1,-2.0,2.2,2.25),(52,2.6,-3.38,2,1.97),(55.1,2.09,-3.48,1.31,1.33),(58.2,2.31,-3.82,.62,.64),(60.34,1.65,-3.81,.08,.08)]]
step=.22
coords=[np.arange(v,w,step) for v,w in [(-8.5,8.5),(-7,8),(40,69)]]
X,Y,Z=np.meshgrid(*coords,indexing='ij');S=np.ones_like(X)*1e3
for idx,row in enumerate(profiles):
 a=np.array(row);zz=np.clip(Z,a[0,0],a[-1,0]);ox,oy,rx,ry=np.moveaxis(PC(a[:,0],a[:,1:],axis=0)(zz),-1,0)
 th=np.arctan2((Y-oy)/ry,(X-ox)/rx)
 d=(np.sqrt(((X-ox)/rx)**2+((Y-oy)/ry)**2)-1-.045*np.sin(th*3+Z*.085)-.025*np.sin(th*5+Z*.24))*np.sqrt(rx*ry)
 d=np.maximum(d,np.maximum(a[0,0]-Z,Z-a[-1,0]))
 k=1.65;h=np.maximum(k-abs(S-d),0)/k;S=np.minimum(S,d)-h*h*k*.25
vol=vtk.vtkImageData();vol.SetDimensions(S.shape);vol.SetOrigin(*[c[0] for c in coords]);vol.SetSpacing(step,step,step)
vol.GetPointData().SetScalars(numpy_to_vtk(S.flatten(order='F'),deep=True))
march=vtk.vtkFlyingEdges3D();march.SetInputData(vol);march.SetValue(0,0);march.Update()
smooth=vtk.vtkWindowedSincPolyDataFilter();smooth.SetInputConnection(march.GetOutputPort());smooth.SetNumberOfIterations(12);smooth.SetPassBand(.12);smooth.NormalizeCoordinatesOn();smooth.Update()
dec=vtk.vtkDecimatePro();dec.SetInputConnection(smooth.GetOutputPort());dec.SetTargetReduction(.935);dec.PreserveTopologyOn();dec.SplittingOff();dec.BoundaryVertexDeletionOff();dec.Update()
po=dec.GetOutput();p=vtk_to_numpy(po.GetPoints().GetData());arr=vtk_to_numpy(po.GetPolys().GetData()).reshape(-1,4)[:,1:]
np.savez_compressed(R/'textures/尾焰几何场.npz',p=p,faces=arr)

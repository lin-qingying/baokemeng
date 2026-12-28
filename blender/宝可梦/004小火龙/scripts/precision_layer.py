"""A point-domain precision weight layer AFTER subdivision, BEFORE skinning.
A deep curved tongue/sulcus can approach an unrelated control loop by <0.1 mm.
Interpolating its cage weights independently causes differing jaw weights at the same 3-D
location and folding. Use the actual post-subdivision rest positions for a monotone jaw
field at the lips; normalize the entire runtime-weight table to four exact influences.
The geometry itself remains the original editable subdivision, with no mesh replacement."""
import bpy,numpy as np,math
from pathlib import Path
def add_precision(skin,rig,tags):
 dg=bpy.context.evaluated_depsgraph_get();armmd=next(m for m in skin.modifiers if m.type=='ARMATURE')
 armmd.show_viewport=False;bpy.context.view_layer.update();dg.update();em=skin.evaluated_get(dg).data
 xyz=np.array([list(v.co) for v in em.vertices]);cage=np.array([list(v.co) for v in skin.data.vertices])
 names=[vg.name for vg in skin.vertex_groups];indices={n:i for i,n in enumerate(names)}
 before=np.zeros((len(xyz),len(names)),dtype=np.float32)
 for v in em.vertices:
  for g in v.groups:before[v.index,g.group]=g.weight
 exec(compile((R/'scripts'/'spatial_limb_weights.py').read_text(),'spatial_limb_weights.py','exec'),globals())
 W=smooth_joints(xyz,before)
 def line(row):
  jj=[i for i,a in enumerate(tags) if a[0]=='j' and a[1]==row and 0<=a[2]<=math.radians(54.01)]
  return cage[sorted(jj,key=lambda i:cage[i,0])]
 up=line(9);lo=line(4)
 smooth=lambda a: (lambda v:v*v*(3-2*v))(np.clip(a,0,1))
 absx=np.abs(xyz[:,0]);z=xyz[:,2];y=xyz[:,1];top=np.interp(absx,up[:,0],up[:,2])
 # Broadly linear in vertical depth across the thin opposing lip surfaces. Only its
 # transitions into throat / temple fade; sub-millimetre concavities get the same transform.
 jw=np.clip((top+.00035-z)/.0500,0,1)
 jw*=smooth((-.049-y)/.047)*smooth((z-.290)/.065)*(1-smooth((absx-.089)/.031))
 jaw=indices['Jaw'];headid=indices['Head'];tid=indices['Tongue']
 old=W[:,jaw]+W[:,tid];area=(old>1e-7)|((z>.339)&(z<.442)&(y<-.074)&(absx<.121))
 for i in np.where(area)[0]:
  # In this domain remaining facial/cervical weights are preserved proportionally.
  common=W[i,headid]+W[i,jaw]+W[i,tid];f=min(float(W[i,tid]),.14)*.14
  j=float(jw[i])*common;W[i,headid]=common-j;W[i,jaw]=j*(1-f);W[i,tid]=j*f
 # Entire oral interior undergoes the same invertible affine map on each side,
 # blending gradually ONLY outside the lips/cheeks into the neck and orbital mask.
 # Existing unclosed mesh is unchanged. This controls actual lip height, not a material.
 inner=smooth((z-.326)/.039)*(1-smooth((z-.438)/.041))*smooth((-.034-y)/.065)*(1-smooth((absx-.088)/.020))
 # Keep some physical alveolar and chin thickness on either side of the lip seam.
 # Upper muzzle should NOT collapse onto the enamel when the lips meet.
 wsoft=.017;QX=np.clip(np.where(absx<wsoft,absx**2/(2*wsoft),absx-wsoft/2)/(.155-wsoft/2),0,1);U=mouthPivots[0][1]+.04380*QX;low=np.interp(absx,lo[:,0],lo[:,2]);high=np.interp(absx,up[:,0],up[:,2]);gap=np.maximum(.0008,U-low)
 inner*=1-smooth((z-high-.0010)/.021)
 inner*=np.minimum(1.,np.maximum(.0007,high-U)/np.maximum(z-U,.0005))
 inner*=np.minimum(1.,gap/np.maximum(U-z,.0005))
 # The very last commissure is only a fraction of a millimetre thick. Entire oral
 # surface and its joined rim must share the exact affine map prior to blending out.
 # Topological adjacency, rather than a separate taper on each close-by fold, guarantees that.
 insidefaces=[p.vertices[:] for p in em.polygons if p.material_index in (2,3,13)]
 mids=np.unique(np.asarray(insidefaces,dtype="i"));inner[mids]=1.
 es=np.array([e.vertices[:] for e in em.edges],dtype="i");seen=set(mids.tolist());front=mids
 for support in (.999,.96,.77,.47,.19):
  adjacent=np.unique(es[np.isin(es,front).any(1)]);front=np.array([i for i in adjacent if i not in seen],dtype="i");seen.update(front.tolist())
  if len(front):
   fade=smooth((absx[front]-.073)/.018)
   inner[front]=np.maximum(inner[front],support*fade*(1-smooth((np.abs(z[front]-U[front])-.0035)/.006)))
 # The minute converging cheek rings just behind the commissure are nearly coplanar.
 # Give the ENTIRE lateral crease a single affine field, including the orange cheek
 # on its far side, rather than ending the influence in one of those tiny rings.
 # The commissure is nearly coplanar over several attached folds, so all of its
 # immediate tissue uses the same local affine transformation about that actual crease.
 corner_z=np.interp(absx,up[:,0],up[:,2])
 from scipy.spatial import cKDTree
 near=cKDTree(xyz[mids]).query(xyz)[0]
 # On the exceptionally compressed commissure rings, shared spatial distance—not
 # topology-ring count—controls the entire soft bank. It ends locally, not across the cheek.
 lateral=smooth((absx-.019)/.021)
 localfac=(1-smooth((near-.0160)/.024))*(1-smooth((z-corner_z-.0065)/.011))
 oralbank=lateral*localfac
 inner=(1-lateral)*inner+lateral*localfac
 nearinside=1-smooth((near-.0028)/.0055);inner=np.maximum(inner,nearinside);oralbank=np.maximum(oralbank,nearinside)
 ocular=np.unique(np.asarray([p.vertices[:] for p in em.polygons if p.material_index in (5,6)],dtype="i"));eye_dist=cKDTree(xyz[ocular]).query(xyz)[0]
 inner*=smooth((eye_dist-.005)/.012)
 # Fade the moving labial bank just behind the anatomical oral commissure; the
 # posterolateral cheek should not inherit a long, flat continuation of the lip.
 # The four gum sockets, tongue and central lips are anterior/medial to this local mask.
 posterior=smooth((absx-.079)/.014)*smooth((y+.133)/.035)
 inner*=1-posterior
 # A mouth closes at its forward lips, not all the way through the jaw on a
 # horizontal plane. Keep a recessed alveolar chamber in BOTH gingival banks.
 # Continuous world-space soft field shared by inner and outer surfaces; it fades
 # before the thin corner rings and does not change the approved rest surface.
 lipup=np.interp(absx,up[:,0],up[:,1]);liplo=np.interp(absx,lo[:,0],lo[:,1]);h=np.clip((z-low)/np.maximum(high-low,.001),0,1)
 front=liplo*(1-h)+lipup*h;dep=y-front
 chamber=.57*smooth((dep+.001)/.021)*(1-smooth((absx-.062)/.020))*smooth((absx-.020)/.018)
 # Identical rigid sagittal lip roll in both banks; only compression along
 # true jaw height differs. Do not interpolate a rolled lip with unrolled skin.
 # This preserves a monotone oriented oral surface through a narrow jaw.
 chamber=chamber/.57*.66*smooth((inner-.87)/.12)


 for i,frac in enumerate(inner):
  if frac<=1e-7:continue
  qx=QX[i];mid=indices['Lip.Roll.Mid'];corner=indices['Lip.Roll.Corner.'+('L' if xyz[i,0]>=0 else 'R')]
  ch=float(chamber[i]);W[i]*=1-frac
  W[i,mid]+=frac*(1-qx)*(1-ch);W[i,corner]+=frac*qx*(1-ch)
  if ch>0:
   W[i,indices['Alveolar.Roll.Mid']]+=frac*(1-qx)*ch
   W[i,indices['Alveolar.Roll.Corner.'+('L' if xyz[i,0]>=0 else 'R')]]+=frac*qx*ch
 # Stationary throat and a rounded advancing mandibular lobe beneath the lower lip.
 # Physical tissue retains dorsoventral thickness. The central lip and the gum socket stay free
 # of the support field, while the pad below them gains short anterior projection.
 chin=smooth((low-z-.0023)/.0105)*smooth((z-.329)/.024)*smooth((-.042-y)/.074)*(1-smooth((absx-.061)/.039))
 chin*=(1-oralbank);W *= (1-chin[:,None]);W[:,indices['Chin.Support']]+=chin
 # Normalize source and game copy identically. Sparse table is exposed on one helper
 # pointcloud, never exported/rendered; all geometry, control cage, bones remain live.
 keep=np.argpartition(W,-4,axis=1)[:,-4:];Q=np.zeros_like(W);k0=np.arange(len(W))[:,None];Q[k0,keep]=W[k0,keep]
 Q[Q<.000001]=0;Q/=Q.sum(1,keepdims=True);W=Q
 maskfile=R/'technical'/'口内皮肤权重订正.json'
 if maskfile.is_file() and not os.environ.get('SKIP_ORAL_RELIEF'):
  exec(compile((R/'scripts'/'oral_bank_correction.py').read_text(),'oral_bank_correction.py','exec'),globals())
  W=oral_bank_refine(W,names,json.loads(maskfile.read_text())['coefficient'])
 exec(compile((R/'scripts'/'tissue_support.py').read_text(),'tissue_support.py','exec'),globals())
 W=living_banks(W,xyz,names,(.16,.15))
 helper=bpy.data.collections.new('内部 · 细分后精度数据（不导出）');bpy.context.scene.collection.children.link(helper)
 me=bpy.data.meshes.new('仅点域 · 最终蒙皮权重');me.from_pydata([(0.,0.,0.)]*len(W),[],[]);me.update();table=bpy.data.objects.new('权重精度表 · 非模型',me);helper.objects.link(table);table.hide_render=True;table.display_type='WIRE';table.hide_set(True);table['用途']='非渲染点域权重精度表；控制笼拓扑改变后用脚本重新生成'
 ng=bpy.data.node_groups.new('曲面精度 · 归一化四权重','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 nn=ng.nodes;L=ng.links.new;ni=nn.new('NodeGroupInput');out=nn.new('NodeGroupOutput');info=nn.new('GeometryNodeObjectInfo');info.inputs['Object'].default_value=table
 index=nn.new('GeometryNodeInputIndex');base=ni.outputs['Geometry']
 for k,name in enumerate(names):
  nm='w'+str(k);attr=me.attributes.new(nm,'FLOAT','POINT');attr.data.foreach_set('value',np.ascontiguousarray(W[:,k],dtype='f'))
  field=nn.new('GeometryNodeInputNamedAttribute');field.data_type='FLOAT';field.inputs['Name'].default_value=nm
  sample=nn.new('GeometryNodeSampleIndex');sample.data_type='FLOAT';sample.domain='POINT';L(info.outputs['Geometry'],sample.inputs['Geometry']);L(field.outputs['Attribute'],sample.inputs['Value']);L(index.outputs['Index'],sample.inputs['Index'])
  store=nn.new('GeometryNodeStoreNamedAttribute');store.data_type='FLOAT';store.domain='POINT';store.inputs['Name'].default_value=name;L(base,store.inputs['Geometry']);L(sample.outputs['Value'],store.inputs['Value']);base=store.outputs['Geometry']
  field.location=(k*280,-350);sample.location=(k*280,-150);store.location=(k*280,110);store.label=name
 L(base,out.inputs['Geometry']);out.location=(len(names)*280,100);new=skin.modifiers.new('权重 · 细分后点域精度','NODES');new.node_group=ng
 idx=list(skin.modifiers).index(armmd);skin.modifiers.move(len(skin.modifiers)-1,idx);armmd.show_viewport=True;bpy.context.view_layer.update();dg.update()
 # Independent readback from evaluated deform groups (not just GN arbitrary attrs).
 read=np.zeros_like(W)
 for v in skin.evaluated_get(dg).data.vertices:
  for g0 in v.groups:read[v.index,g0.group]=g0.weight
 assert np.max(np.abs(read-W))<.00001,(np.abs(read-W).max(),'Precision layer inactive')

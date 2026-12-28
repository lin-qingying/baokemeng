"""Rebuild the locked artwork with an integer attribute and a point-domain anatomical map.
No positional line is changed. rig_setup independently checks cage/evaluated coordinate identity
against the visually approved Blender file, before normalization, grouping or skinning."""
from pathlib import Path
import os
__file__=str(Path(__file__).with_name('create.py'));R=Path(__file__).resolve().parent.parent
seed=Path(os.environ['SEED']);s=seed.read_text()
def add(anchor,after):
 global s
 assert s.count(anchor)==1,anchor;s=s.replace(anchor,anchor+after)
add('M=Model(); rings=[]; types=[]; us=[]','\nsemantic={}\ndef tag(inds,k,*vv):\n for q in inds:semantic[q]=[k]+list(vv)')
add("def at(l,v):return types.index((l,v))","\nfor ring,(lab,v) in zip(rings,types):\n for j,id in enumerate(ring):tag([id],lab,float(v),A(j))")
add('M.link(prev,row);prev=row',';tag(row,"EyeTransition",s,portion)')
add('suv=mid+(out-mid)*sf; nxt=[M.vert(eyep(s,uv,d)) for uv in suv]',';tag(nxt,"Eye",s,sf)')
add('center=M.vert(eyep(s,mid,.53))',';tag([center],"Eye",s,0)')
add('nr=[M.vert(dorsum(ph,r)) for ph in phis];M.link(prev,nr,mi);prev=nr','\n for iv,ph in zip(nr,phis):tag([iv],"Tongue",r,float(ph))')
add('nex=[M.vert(p) for p in ps];M.link(prev,nex,mi);prev=nex;outgroups.append(nex)',';tag(nex,h["name"],s,len(outgroups)-1)')
add('nex=vals;M.link(ring,nex);ring=nex',';tag(nex,"Digit",s,k,w)')
add('M.link(ring,arr,claw);ring=arr',';tag(arr,"Toe",s,kk,w)')
add('M.face(prev)\n# Project','') if False else None
add('me.from_pydata([[v*.006 for v in p] for p in self.v],[],self.f);me.update()','\n  if name.startswith("皮肤"):\n   attr=me.attributes.new("cage_id","INT","POINT");attr.data.foreach_set("value",np.arange(len(me.vertices),dtype=np.int32))')
add("skin=M.obj('皮肤 · 颅面口腔胸腹四肢尾一体',cols[0],2)",'''\nimport json
attr=skin.data.attributes['cage_id'];ids=np.empty(len(attr.data),dtype=np.int32);attr.data.foreach_get('value',ids)
(OUT/'角色解剖点域.json').write_text(json.dumps({'tags':[semantic.get(int(i),['Other']) for i in ids],'raw':[[round(float(q),7) for q in M.v[i]] for i in ids]},separators=(',',':')))
''')
exec(compile(s,__file__,'exec'),globals())

"""烈空坐普通形态：可编辑控制笼、IK/FK 骨架、飞行动作及独立 GLB。"""
import json, math, sys
from math import sin,cos,sqrt,pi,radians
from bisect import bisect_right
from pathlib import Path
import numpy as np
import bpy,bmesh
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parents[1]
WORK=HERE.parents[2]/'.screenshots'/'.tmp'/'rq384'
sys.path.insert(0,str(HERE.parents[1]/'生物建模模板库'/'_共享'/'scripts'))
sys.dont_write_bytecode=True
import tb_core as core
from tb_shapes import MeshData,cr_points
core.LIB_ROOT=str(WORK)
draft='--draft' in sys.argv
b=core.TemplateBuilder(dict(number='384',cn='烈空坐',en='Rayquaza',slug='rayquaza'),draft)
b.folder=str(HERE)
b.renders=str(HERE/'renders')
b.rig.name=b.arm.name='Rayquaza.Rig'
sc=b.scene
bpy.context.preferences.filepaths.save_version=0
T=pi*2
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))

def mat(name,hexcol,rough=.35,metal=.04,coat=.18,lit=0.):
    """视口基色与渲染基色一致，按色区独立保留材质槽。"""
    m=bpy.data.materials.new(name)
    c=core.srgb([k/255 for k in bytes.fromhex(hexcol)])
    m.diffuse_color=c
    m.roughness,m.metallic=rough,metal
    bs=m.node_tree.nodes.get('Principled BSDF')
    for k,val in [('Base Color',c),('Roughness',rough),('Metallic',metal),
                  ('Coat Weight',coat),('Coat Roughness',.23),('Emission Color',c),('Emission Strength',lit)]:
        bs.inputs[k].default_value=val
    return m

jade=mat('龙鳞 · Jade','079762',.35,.13,.21)
sea=mat('鳍面 · Malachite','10875e',.33,.16)
light=mat('翡光 · Viridian','35b77c',.29,.15)
belly=mat('腹甲 · Celadon','4cae86',.39)
pine=mat('甲隙 · Pine','03503e',.35,.14)
black=mat('节环 · Obsidian','101724',.32,.21)
ink=mat('眼眶 · Ink','070913',.29)
gold=mat('环纹 · Aureate','ffcf25',.26,.42,.24,.19)
sun=mat('金边 · Citron','ffec73',.21,.39,.3,.13)
red=mat('鳍缘 · Vermilion','f5314e',.31,.09)
wine=mat('唇线 · Carmine','a9193c',.39)
ivory=mat('牙爪 · Ivory','fff7e4',.26,.06)
mouth=mat('口腔 · Garnet','4c1128',.48)
tongue=mat('舌面 · Coral','ed6778',.37)
iris=mat('虹膜 · Amber','ffda30',.19,.09,.38,.6)
glint=mat('眼神光 · Light','fffcf3',.14,0,.32,1.45)

# 单只宝可梦沿用自身配色；金属、宝石和模板皮肤不进入成品。
for material in [jade,sea,light,belly,pine,black,gold,sun,red,wine,ivory]:
    material.metallic=0.
    shader=material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Metallic'].default_value=0.
    shader.inputs['Coat Weight'].default_value=.035
    shader.inputs['Roughness'].default_value=.52 if material not in [gold,sun] else .59
    shader.inputs['Emission Strength'].default_value=0.
gold.name='黄纹 · Yellow'
sun.name='黄纹边缘 · YellowEdge'

# 飞行盘姿沿弧长参数化。吻端到后脑的长度同中心线相加作为标称体长。
ctrl=[(-.455,-.88,2.52),(-.082,-.531,2.612),(.366,-.287,2.572),
      (.748,-.246,2.305),(.875,-.355,1.871),(.79,-.614,1.418),
      (.396,-.869,.981),(-.215,-.976,.739),(-.869,-.847,.713),
      (-1.336,-.495,.904),(-1.507,.064,1.188),(-1.27,.668,1.47),
      (-.642,1.022,1.613),(.102,1.129,1.534),(.901,1.208,1.224),
      (1.566,1.128,.972),(2.041,.829,.936),(2.412,.436,1.065)]
path=cr_points([V(p) for p in ctrl],40)
arc=[0.]
for a,c in zip(path,path[1:]):arc.append(arc[-1]+(c-a).length)
length=arc[-1]
S=7./(length+1.015)
tan=[(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized() for i in range(len(path))]
right=[tan[0].cross(Z).normalized()]
for u,v in zip(tan,tan[1:]):right.append((u.rotation_difference(v)@right[-1]).normalized())
def frame(d):
    i=max(0,min(len(arc)-2,bisect_right(arc,d)-1))
    t=(d-arc[i])/(arc[i+1]-arc[i])
    p=path[i].lerp(path[i+1],t)
    y=tan[i].lerp(tan[i+1],t).normalized()
    z=right[i].lerp(right[i+1],t).cross(y).normalized()
    return p,y.cross(z),y,z
origin=path[0]
hx=right[0]
hy=(tan[0]+Z*.045).normalized()
hz=hx.cross(hy).normalized()
def head(p):
    x,y,z=p
    return origin+hx*x+hy*y+hz*z

# 主躯干从肩带向头尾分两支，避免尾端操控时带动整个头部。
N=24
names=[f'Body.{i+1:02}' for i in range(N)]
P=[frame(i*length/N)[0] for i in range(N+1)]
b.bone('Root',(0,0,0),(0,0,.32),None,True,'0 · 总控')
for i in range(4,N):
    b.bone(names[i],S*P[i],S*P[i+1],names[i-1] if i>4 else 'Root',True,'1 · 躯干与颈')
for i in range(3,-1,-1):
    b.bone(names[i],S*P[i+1],S*P[i],names[i+1],True,'1 · 躯干与颈')
b.bone('Head',S*origin,S*head((0,-1.015,0)),names[0],True,'2 · 头部')
b.bone('Jaw',S*head((0,-.247,-.048)),S*head((0,-.827,-.441)),'Head',True,'2 · 头部')
b.ik_limb('Head','','Head','Head','Head',joint_pos=S*head((0,-1.015,0)),
          chain_count=5,copy_rot=False,calibrate=False,ctrl_name='IK.Head',
          target_name='Target.Head',ctrl_size=.25,ctrl_pos=S*head((0,-1.32,0)))
b.ik_limb('Tail','',names[-1],names[-1],names[-1],joint_pos=S*P[-1],
          chain_count=7,copy_rot=False,calibrate=False,ctrl_name='IK.Tail',
          target_name='Target.Tail',ctrl_size=.19,ctrl_pos=S*P[-1]+V((.12,-.11,0)))

def mix(d):
    """截面及其环纹用同一弧长混合骨权重，盘体交错处不会吸附到别段。"""
    q=max(0,min(N-1,d/length*N-.5))
    i=min(N-2,int(q))
    t=q-i
    t=t*t*(3-2*t)
    return {k:w for k,w in [(names[i],1-t),(names[i+1],t)] if w>0}

arms={}
shoulder_dist=arc[4*40]-.085
center,rx,ty,up=frame(shoulder_dist)
for side,s in [('L',1),('R',-1)]:
    sh=center+V((s*.257,-.083,0))
    el=sh+V((s*.37,-.053,-.39))
    wr=sh+V((s*.343,-.49,-.565))
    hand=wr+V((s*.012,-.195,-.053))
    arms[side]=(sh,el,wr,hand)
    a,c,h=('Arm.'+k+'.'+side for k in ('Upper','Fore','Hand'))
    b.bone(a,S*sh,S*el,names[4])
    b.bone(c,S*el,S*wr,a)
    b.bone(h,S*wr,S*hand,c)
    for j in (-1,0,1):
        base=hand+V((.112*j,-.038,.026*abs(j)))
        tip=base+V((.073*j,-.187,-.087))
        b.bone(f'Claw.{j+2}.'+side,S*base,S*tip,h)
    b.ik_limb('Arm',side,a,c,h,joint_pos=S*wr,ctrl_pos=S*wr,ctrl_size=.142,
              pole_pos=S*(el+V((s*.44,.46,-.35))),pole_size=.085)
b.finish_rig()
rig=b.rig
rig['ik_fk']=0.
rig['length_m']=7.
rig['length_reference']='吻端至尾尖中心线 · 盘姿的包围盒高度随姿态变化'
bpy.context.view_layer.update()

def oval(o,u,v,n=16,exp=1.):
    def power(t):return math.copysign(abs(t)**exp,t)
    return [V(o)+u*power(cos(T*j/n))+v*power(sin(T*j/n)) for j in range(n)]

def loft(name,group,rows,mats,skin,paint=None,sub=1,loop=False):
    """生成带材质分区、连续 UV 和逐截面权重的闭合控制笼。"""
    n,m=len(rows[0]),len(rows)
    assert all(len(r)==n for r in rows)
    vs=[v*S for r in rows for v in r]
    fs=[];mi=[]
    for i in range(m if loop else m-1):
        a,c=n*i,n*((i+1)%m)
        for j in range(n):
            k=(j+1)%n
            fs.append((a+j,a+k,c+k,c+j))
            mi.append(paint(i,j) if paint else 0)
    if not loop:
        fs.extend([tuple(range(n-1,-1,-1)),tuple(range(n*(m-1),n*m))])
        mi.extend([mi[0],mi[-1]])
    skinrows=not isinstance(skin,(str,dict))
    o=b.add_part(name,MeshData(vs,fs,True,mi),mats,weights={} if skinrows else
                 ({skin:1} if isinstance(skin,str) else skin),group=group,subsurf=sub)
    if skinrows:
        assert m==len(skin)
        for i,weights in enumerate(skin):
            for bone,w in weights.items():
                if bone not in o.vertex_groups:o.vertex_groups.new(name=bone)
                o.vertex_groups[bone].add(list(range(n*i,n*i+n)),w,'REPLACE')
    d=o.data
    uv=d.uv_layers.new(name='Sweep')
    for f in d.polygons:
        for l in f.loop_indices:
            i,j=divmod(d.loops[l].vertex_index,n)
            if f.index>=n*(m-1) and not loop:
                coord=(.5+.46*cos(T*j/n),.5+.46*sin(T*j/n))
            else:
                if f.index%n==n-1 and j==0:j=n
                if loop and f.index//n==m-1 and i==0:i=m
                coord=(j/n,i/(m if loop else m-1))
            uv.data[l].uv=coord
    return o

def cord(name,group,pts,rr,mat,skin,sub=1,n=8):
    rings=[]
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        u=t.orthogonal().normalized() if i==0 else (u-t*t.dot(u)).normalized()
        r=rr[i] if type(rr) in (list,tuple) else rr
        rings.append(oval(p,u*r,t.cross(u)*r,n))
    return loft(name,group,rings,mat,skin,sub=sub)

def lens(name,group,p,u,v,w,material,skin,n=16,expo=1.):
    rows=[oval(p+w*sin(a),u*cos(a),v*cos(a),n,expo) for a in map(radians,(-86,-64,-38,0,38,64,86))]
    return loft(name,group,rows,material,skin)


def radius(d):
    """在肩部略增厚，越过第二段鳍后收细至尾尖。"""
    return float(np.interp(d,[0,.43,1.32,1.87,2.35,3.9,5.2,6.4,7.65,8.6,9.35,9.96,10.32,10.58,length],
                           [.222,.231,.25,.294,.31,.278,.25,.224,.202,.166,.134,.109,.083,.048,.004]))

def radial(d,a):
    p,u,t,v=frame(d)
    return u*cos(a)+v*sin(a)
def on(d,a,h=0.):
    return frame(d)[0]+radial(d,a)*(radius(d)+h)
def sample(d0,d1,n):
    return [d0+(d1-d0)*i/n for i in range(n+1)]


def skin_surface(name):
    """从实际细分表面建立投影，避免纹路按控制笼半径构建后沉入皮肤。"""
    bpy.context.view_layer.update()
    ev=bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    mesh.calc_loop_triangles()
    # loft 的输入使用设计坐标，表面投影须与输入处于同一坐标空间。
    tree=BVHTree.FromPolygons([v.co/S for v in mesh.vertices],[t.vertices[:] for t in mesh.loop_triangles],all_triangles=True)
    ev.to_mesh_clear()
    return tree


def surface_stroke(name,group,points,width,skin,surface):
    """沿表面生成闭合的薄色带，宽度和法向厚度独立控制。"""
    rows=[]
    for i,point in enumerate(points):
        center,normal,index,distance=surface.find_nearest(point)
        assert distance<.08,(name,distance)
        tangent=points[min(i+1,len(points)-1)]-points[max(i-1,0)]
        across=tangent.cross(normal).normalized()
        ring=[]
        for k in range(8):
            angle=T*k/8
            p=center+across*width*cos(angle)
            close,out,index,distance=surface.find_nearest(p)
            ring.append(close+out*(.0018+.0004*sin(angle)))
        rows.append(ring)
    return loft(name,group,rows,gold,skin,sub=0)
def tubes():
    seams=[0,1.48,2.263,3.65,4.67,6.29,7.14,9.69,length]
    # 整体鳞甲、暗色活动关节和带高光的收边使用同一网格。
    levels=[(-.17,-.047,0),(-.12,0,0)]
    for i,(a,c) in enumerate(zip(seams,seams[1:])):
        for x in sample(a+.069,c-.069,math.ceil((c-a)/.066)):
            levels.append((x,0,i))
        if c!=length:
            for off,r in [(-.041,.004),(-.027,.002),(-.019,-.012),(-.016,-.019),
                          (.016,-.019),(.019,-.012),(.027,.002),(.041,.004)]:
                levels.append((c+off,r,i))
    levels.extend([(length-.019,0,7),(length,0,7)])
    def colors(i,j):
        d=(levels[i][0]+levels[i+1][0])*.5
        e=min(abs(d-k) for k in seams[1:-1])
        if e<.026:return 2
        if e<.042:return 3
        if 22<=j<26 and d<9.68:return 1
        return 0
    rows=[]
    for d,h,_ in levels:
        p,u,t,v=frame(d)
        r=radius(d)+h
        rows.append(oval(p,u*r,v*r,32))
    loft('Body.Coils','Body',rows,[jade,belly,black,pine],[mix(d) for d,h,_ in levels],colors,1)
    surface=skin_surface('Body.Coils')
    # 螺旋段侧面的环形饰纹，沿圆柱展开面定义，内外缘独立倒圆。
    def stripe(name,points,size):
        values=cr_points([V((d,a,0)) for d,a in points],6)
        surface_stroke(name,'Accents',[on(v.x,v.y) for v in values],size,[mix(v.x) for v in values],surface)
    def emblem(name,d,a,w,h):
        rows=[];skin=[]
        band=min(.026,h*.24)
        for j in range(96):
            q=T*j/96
            row=[]
            for k in range(8):
                ang=T*k/8
                l=d+(w+band*cos(ang))*cos(q)
                th=a+(h+band*cos(ang))*sin(q)/radius(d)
                point=on(l,th)
                close,normal,index,distance=surface.find_nearest(point)
                assert distance<.02,(name,distance)
                row.append(close+normal*(.0018+.0004*sin(ang)))
            rows.append(row)
            skin.append(mix(d+w*cos(q)))
        loft(name,'Accents',rows,[gold,sun],skin,lambda i,j:int(j==1),0,True)
    for index,(start,stop,marks) in enumerate([
        (2.278,3.63,[(2.671,.227,.154),(3.295,.215,.143)]),
        (4.69,6.266,[(5.08,.222,.143),(5.849,.234,.14)]),
        (7.16,9.67,[(7.59,.215,.122),(8.385,.209,.103),(9.19,.181,.089)])]):
        for k,angle in enumerate([0,pi,-pi/2]):
            if k==2 and index==0:continue
            a=start
            for j,(d,w,h) in enumerate(marks):
                key=f'{index}.{k}.{j}'
                stripe('Mark.Link.'+key,[(x,angle) for x in sample(a,d-w+.01,8)],min(.021,h*.158))
                emblem('Mark.Orbit.'+key,d,angle,w,h)
                a=d+w-.01
            stripe(f'Mark.End.{index}.{k}',[(x,angle) for x in sample(a,stop,7)],.016)
    for s in [1,-1]:
        # 头顶环纹向两侧分叉后在颈背汇合。
        values=[(-.044,1.10),(.11,1.11),(.213,1.09),(.249,.99),(.315,.53),(.364,.42),
                (.47,.418),(.64,.42),(.85,.423),(1.029,.414),(1.21,.413),(1.28,.47),(1.321,.92),(1.36,1.37),(1.402,1.571)]
        stripe('Neck.Script.'+str(s),[(d,a if s==1 else pi-a) for d,a in values],.019)
    for k,a in enumerate([0,pi]):
        stripepts=[(1.49,a),(1.632,a),(1.772,a+.26),(1.934,a+.66),(2.088,a+.13),(2.181,a),(2.25,a)]
        cord('Body.Chevron.'+str(k),'Body',[on(x,t,.001) for x,t in stripepts],.026,black,[mix(x) for x,t in stripepts])
tubes()

def fin_group(idx,a,c,extension,angles):
    """薄翼的正反两面、根部、斜切翼尖及朱红包边组成一个闭合实体。"""
    for j,ang in enumerate(angles):
        tail=idx==4
        guide=(a+c)*.5
        span=(c-a)
        blade=radial(guide,ang)
        t=frame(guide)[2]
        across=t.cross(blade).normalized()
        # 单排中剖面由根部向外逐渐收窄，尾部采用长三角形。
        rows=[];weights=[]
        outline=[(0,-.4),(.01,-.85),(.041,-1),(.061,-1),(.49,-.73),(.927,-.87),
                 (.95,-.91),(.991,-.73),(1,0),(.991,.73),(.95,.91),(.927,.87),
                 (.49,.73),(.061,1),(.041,1),(.01,.85),(0,.4)]
        for f in [-.32,-.18,.025,.43,.816,.878,.94,.982,1]:
            v=max(f,0)
            p0=a+span*(v*.84 if tail else .205*v)
            p1=c+span*(v*.218 if tail else .039*v)
            if tail:p1=min(p1,length-.024)
            row=[]
            for u,k in outline:
                d=p0+(p1-p0)*u
                surf=on(d,ang)
                end=on(guide,ang)+t*(d-guide)+extension*blade
                point=surf.lerp(end,f) if f>0 else surf+blade*(extension*f)
                point+=across*(k*(.031 if not tail else .021)*(1-.54*v))
                row.append(point)
            rows.append(row)
            weights.extend([mix(p0+(p1-p0)*u) for u,k in outline])
        def paint(i,j):
            return 1 if (j<=1 or j>=14 or 6<=j<=9 or i>=5) else 2 if j in (2,5,10,13) or i==4 else 0
        ob=loft(f'Fin.Sail.{idx}.{j}','Accents',rows,[sea,red,pine],mix(guide),paint,1)
        ob.vertex_groups.clear()
        for vi,gs in enumerate(weights):
            for bn,w in gs.items():
                if bn not in ob.vertex_groups:ob.vertex_groups.new(name=bn)
                ob.vertex_groups[bn].add([vi],w,'REPLACE')
fin_group(1,1.46,2.24,.418,[pi/2,pi,0])
fin_group(2,3.694,4.62,.37,[0,pi/2,pi,3*pi/2])
fin_group(3,6.33,7.10,.338,[0,pi/2,pi,3*pi/2])
fin_group(4,9.73,10.476,.289,[0,pi/2,pi,3*pi/2])


def sculpt_head():
    """以颌关节为中心建立上下颌，吻缘和上颚在同一截面闭合。"""
    # 前后位置、半宽、横向唇线、头顶
    spans=[(-1.016,.025,-.128,-.059),(-.998,.121,-.116,-.016),
           (-.945,.212,-.082,.06),(-.843,.256,-.053,.119),
           (-.69,.28,-.047,.204),(-.529,.317,-.035,.299),
           (-.385,.327,-.015,.345),(-.257,.314,.018,.348),
           (-.132,.285,-.037,.304),(.021,.245,-.128,.26),
           (.123,.218,-.152,.211),(.18,.151,-.133,.145)]
    shape=[(1,.20),(.987,.39),(.87,.67),(.67,.848),(.325,.979),(.077,1.04),
           (0,1.045),(-.077,1.04),(-.325,.979),(-.67,.848),(-.87,.67),
           (-.987,.39),(-1,.20),(-1,.076),(-.986,.01),(-.93,-.025),(-.744,-.034),
           (-.66,.022),(-.36,.091),(0,.121),(.36,.091),(.66,.022),(.744,-.034),
           (.93,-.025),(.986,.01),(1,.076)]
    rows=[[head((w*u,y,z+(cap-z)*f)) for u,f in shape] for y,w,z,cap in spans]
    def muzzle(i,j):
        if 1<=i<=6 and 13<=j<=24:
            return 2 if 16<=j<=21 else 1
        if j in [5,6] and i<6:return 3
        return 0
    loft('Head.Skull','Head',rows,[jade,red,mouth,light],'Head',muzzle,2)
    skull_surface=skin_surface('Head.Skull')
    # 带口腔深度的下颌，红色侧边延伸至后方转轴。
    jaw=[(-.872,.028,-.454,.024),(-.852,.096,-.45,.061),
         (-.801,.16,-.44,.091),(-.728,.208,-.416,.107),
         (-.573,.227,-.336,.119),(-.416,.224,-.222,.138),
         (-.317,.241,-.114,.148),(-.24,.248,-.022,.164),
         (-.141,.23,-.013,.153),(-.07,.18,.015,.11)]
    profile=[(1,.09),(.981,.25),(.837,.42),(.746,.422),(.63,.344),
             (0,.28),(-.63,.344),(-.746,.422),(-.837,.42),(-.981,.25),
             (-1,.09),(-.998,-.063),(-.907,-.227),(-.647,-.474),(0,-.596),
             (.647,-.474),(.907,-.227),(.998,-.063)]
    rows=[[head((u*w,y,z+f*h)) for u,f in profile] for y,w,z,h in jaw]
    loft('Head.Mandible','Head',rows,[jade,red,wine,mouth],'Jaw',
         lambda i,j:0 if i>=7 or 12<=j<16 else (3 if 3<=j<=6 else 2 if j in [11,16] else 1),2)
    rows=[oval(head((0,y,z)),hx*width,hz*height,16,.72) for y,z,width,height in [
        (-.83,-.427,.042,.012),(-.77,-.387,.104,.03),(-.668,-.341,.142,.044),
        (-.55,-.263,.149,.049),(-.459,-.164,.153,.06),(-.371,-.083,.14,.086),(-.28,-.033,.078,.053)]]
    loft('Mouth.Tongue','Face',rows,[tongue,wine],'Jaw',lambda i,j:int(i>=4 or j>8),2)
    lens('Mouth.Palate','Face',head((0,-.322,-.054)),hx*.219,hy*.088,hz*.165,mouth,'Head')
    for sign,side in [(1,'L'),(-1,'R')]:
        def h(x,y,z):return head((x*sign,y,z))
        def line(n,pts,r,m,bone='Head'):
            if m==gold:
                surface_stroke(n+'.'+side,'Face',cr_points([h(*q) for q in pts],8),r,bone,skull_surface)
                return
            cord(n+'.'+side,'Face',[h(*q) for q in pts],r,m,bone)
        # 斜切黑眼窝从吻部向鬓角挑起。
        eyeprof=[(-.878,.231,.012,.004),(-.791,.263,.032,.028),
                 (-.663,.286,.062,.069),(-.54,.306,.109,.083),(-.458,.313,.151,.057),
                 (-.359,.311,.196,.027),(-.269,.295,.243,.002)]
        rows=[oval(h(x,y,z),hx*sign*.026,hz*d,12,.75) for y,x,z,d in eyeprof]
        loft('Eye.Mask.'+side,'Face',rows,ink,'Head',sub=2)
        normal=(hx*sign-hy*.24+hz*.18).normalized()
        u=(hy+hx*(sign*.24)).normalized()
        v=normal.cross(u)*sign
        p=h(.32,-.587,.086)
        for name,mat,w,d,depth,offset in [
            ('Limbus',black,.077,.072,.018,.0),('Iris',iris,.058,.057,.014,.012),
            ('Pupil',ink,.020,.043,.009,.023)]:
            lens('Eye.'+name+'.'+side,'Face',p+normal*offset,u*w,v*d,normal*depth,mat,'Head')
        lens('Eye.Glint.'+side,'Face',p+normal*.032-u*.009+v*.021,u*.008,v*.009,normal*.004,glint,'Head',12)
        line('Head.Brow',[(.212,-.902,.015),(.264,-.77,.075),(.288,-.62,.149),
              (.309,-.466,.206),(.308,-.317,.244),(.284,-.215,.259)],
             [.004,.019,.029,.031,.021,.002],jade)
        line('Head.Cheek',[(.232,-.885,-.026),(.279,-.731,-.021),(.314,-.563,.003),
              (.332,-.456,.033),(.321,-.319,.128),(.286,-.209,.169)],
             [.002,.014,.021,.028,.036,.003],sea)
        line('Mouth.Smile',[(.252,-.806,-.044),(.283,-.69,-.041),(.322,-.476,-.021),
              (.33,-.361,-.004),(.318,-.256,.034),(.304,-.201,.043)],
             [.001,.014,.019,.023,.014,.002],red)
        # 弯曲獠牙与下牙交错排列，留出闭合空间。
        for high,teeth in [(True,[(.151,-.93,-.068,.128),(.218,-.773,-.04,.091),
                                   (.243,-.589,-.03,.069),(.24,-.459,-.027,.052)]),
                           (False,[(.126,-.794,-.429,.065),(.174,-.683,-.365,.069),(.177,-.55,-.284,.066)])]:
            for k,(x,y,z,d) in enumerate(teeth):
                pts=[h(x-.014*t,y+d*t*t*.305,z+d*t*(-1 if high else 1)) for t in [-.14,0,.25,.63,.93,1]]
                cord(('Fang.' if high else 'Tooth.')+str(k)+'.'+side,'Face',pts,
                     [d*f for f in [.25,.38,.32,.19,.058,.019]],ivory,'Head' if high else 'Jaw',1,10)
        # 鼻孔与鼻梁两侧的短脊。
        lens('Nostril.'+side,'Face',h(.124,-.925,.047),
             hx*.018,(hy+hz*.7).normalized()*.047,(hz-hy*.7).normalized()*.012,ink,'Head',12)
        line('Muzzle.Ridge',[(.021,-.986,-.008),(.046,-.906,.091),(.075,-.779,.164),
             (.121,-.626,.244),(.223,-.438,.292)], [.003,.01,.014,.019,.003],sea)
        # 头部四支后掠角。截面在靠近斜切处加支撑线，保留锐利剪影。
        for idx,sections in enumerate([
            [(.211,-.46,.16,.069,.065),(.281,-.39,.221,.099,.107),(.355,-.315,.319,.064,.088),
             (.457,-.192,.462,.049,.097),(.538,-.04,.578,.046,.161),(.568,.012,.621,.043,.181),
             (.602,.05,.663,.039,.169),(.834,.318,.937,.021,.037),(.861,.348,.967,.012,.024)],
            [(.224,-.384,.048,.069,.085),(.287,-.333,.011,.093,.092),(.35,-.255,-.083,.064,.081),
             (.431,-.115,-.223,.045,.071),(.535,.057,-.382,.029,.051),(.602,.161,-.487,.008,.011)]]):
            axis=(hy*.77-hz*.638).normalized()
            if idx:axis=(hy*.72+hz*.69).normalized()
            rings=[oval(h(x,y,z),hx*sign*w,axis*d,12,.57) for x,y,z,w,d in sections]
            loft(f'Horn.{idx}.'+side,'Head',rings,[jade,sea,light],'Head',
                 lambda i,j:2 if j in [8,9] else 1 if 2<=j<5 else 0,2)
        line('Head.Sigil',[(.0,-.612,.271),(.096,-.591,.275),(.165,-.525,.28),
             (.214,-.437,.276),(.218,-.338,.295),(.164,-.241,.309),(.075,-.209,.325),
             (.0,-.201,.337)],.019,gold)
        line('Head.Rune',[(.18,-.243,.306),(.162,-.19,.303),(.129,-.099,.272),
              (.101,-.015,.228),(.102,.062,.207)],.019,gold)
sculpt_head()


def forelimbs():
    for side,s in [('L',1),('R',-1)]:
        sh,el,wr,hand=arms[side]
        arm='Arm.Upper.'+side
        fore='Arm.Fore.'+side
        paw='Arm.Hand.'+side
        # 相接处混合肩、肘骨，前臂到腕关节逐渐展开。
        lens('Arm.Deltoid.'+side,'Limbs',sh,X*.171,Y*.16,Z*.159,jade,{arm:.59,names[4]:.41})
        def sleeve(key,start,end,offsets,upper,lower):
            axis=(end-start).normalized()
            u=axis.cross(Z).normalized()
            v=axis.cross(u)
            rings=[oval(start.lerp(end,t),u*w,v*r,14,.86) for t,w,r in offsets]
            weights=[{upper:1.} for _ in rings]
            weights[-2]={upper:.8,lower:.2}
            weights[-1]={upper:.56,lower:.44}
            loft('Arm.'+key+'.'+side,'Limbs',rings,[jade,sea],weights,
                 lambda i,j:1 if 9<=j<12 else 0,2)
        sleeve('Biceps',sh,el,[(0,.086,.083),(.06,.11,.11),(.32,.093,.09),
            (.73,.071,.075),(.97,.083,.083),(1.045,.061,.064)],arm,fore)
        sleeve('Bracer',el,wr,[(-.101,.049,.043),(-.051,.092,.09),(.104,.11,.113),
            (.443,.115,.106),(.794,.118,.119),(1.044,.137,.137)],fore,paw)
        lens('Arm.Elbow.'+side,'Limbs',el,X*.094,Y*.09,Z*.096,sea,{arm:.46,fore:.54})
        lens('Arm.Palm.'+side,'Limbs',hand+Y*.073,X*.192,Y*.215,Z*.144,jade,paw,16,.72)
        for j in [-1,0,1]:
            key=f'{j+2}.'+side
            base=hand+V((j*.112,-.038,.026*abs(j)))
            bn='Claw.'+key
            lens('Knuckle.'+key,'Limbs',base,X*.083,Y*.103,Z*.081,jade,{paw:.49,bn:.51},12,.78)
            pts=[base+V((.066*j*t,-.212*t,-.104*t*t+.019*sin(pi*t))) for t in [.1,.26,.45,.692,.873,1]]
            cord('Claw.'+key,'Limbs',pts,[.043,.065,.058,.041,.022,.002],ivory,bn,2,10)
forelimbs()


def normalize_model():
    """按项目标准校准最终网格总高 7 米、最低点 z=0；缩放写入顶点和骨骼。"""
    global S
    deps=bpy.context.evaluated_depsgraph_get()
    points=[]
    for ob in b.parts:
        ev=ob.evaluated_get(deps)
        mesh=ev.to_mesh()
        points.extend(v.co.copy() for v in mesh.vertices)
        ev.to_mesh_clear()
    floor=min(p.z for p in points)
    height=max(p.z for p in points)-floor
    factor=7./height
    shift=V((0,0,-floor*factor))
    for ob in b.parts:
        for vertex in ob.data.vertices:vertex.co=vertex.co*factor+shift
        ob.data.update()
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for bone in b.arm.edit_bones:
        bone.head=bone.head*factor+shift
        bone.tail=bone.tail*factor+shift
    b.arm.edit_bones['Root'].head=(0,0,0)
    b.arm.edit_bones['Root'].tail=(0,0,.32*factor)
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.select_set(False)
    for bone in rig.pose.bones:
        if bone.custom_shape:bone.custom_shape_scale_xyz=V(bone.custom_shape_scale_xyz)*factor
    S*=factor
    rig['height_m']=7.
    rig['length_m']=S*(length+1.015)
    rig['length_reference']='按项目规范校准盘旋模型总高 7 米；中心线长度单独记录'
    coords=[vertex.co for ob in b.parts for vertex in ob.data.vertices]
    b.bbox_min=V(tuple(min(p[i] for p in coords) for i in range(3)))
    b.bbox_max=V(tuple(max(p[i] for p in coords) for i in range(3)))
    bpy.context.view_layer.update()


normalize_model()

def camera(view):
    """以最终网格投影控制包围范围，让盘姿在各机位均完整入镜。"""
    az,el={'hero':(8,15),'side':(61,12),'back':(191,20),'face':(16,9),
           'front':(0,0),'top':(-14,68)}[view]
    d=V((sin(radians(az)),-cos(radians(az)),math.tan(radians(el)))).normalized()
    rot=(-d).to_track_quat('-Z','Y')
    right,up=rot@X,rot@Y
    cam=sc.camera
    # 按当前形变后的网格取景，动作静帧同样保留完整剪影。
    deps=bpy.context.evaluated_depsgraph_get()
    pts=[]
    for ob in b.parts:
        if view=='face' and ob.users_collection[0] not in [b.groups['Head'],b.groups['Face']]:
            continue
        ev=ob.evaluated_get(deps)
        mesh=ev.to_mesh()
        pts.extend(ob.matrix_world@v.co for v in mesh.vertices)
        ev.to_mesh_clear()
    def limits(vec):
        v=[vec.dot(p) for p in pts]
        return (max(v)+min(v))*.5,max(v)-min(v)
    x,w=limits(right);y,h=limits(up)
    target=x*right+y*up
    cam.data.type='ORTHO'
    cam.data.ortho_scale=max(w,h)*1.137
    cam.location=target+d*6
    cam.rotation_euler=rot.to_euler()
    bpy.context.view_layer.update()

b.stage_radius=1.667
b.build_studio()
# 棚拍只提供背景、相机和灯光，不保留模板的台座或金属环。
for name in ['Studio.Plinth','Studio.Dais','Studio.Inlay','Studio.Cyclorama']:
    bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
bg=sc.world.node_tree.nodes['Background']
bg.inputs['Color'].default_value=(.18,.20,.23,1)
bg.inputs['Strength'].default_value=.35
for ob in b.col_studio.objects:
    if ob.type=='LIGHT':
        ob.location*=2.5
        ob.data.energy*=6.25
        ob.data.color=(1,1,1)
        core.look_at(ob,V((0,0,3.5)))
camera('hero')
sc.cycles.device='CPU' if draft else 'GPU'
if not draft:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='CUDA'
    prefs.get_devices()
    for dev in prefs.devices:dev.use=dev.type=='CUDA'
sc.cycles.denoising_use_gpu=False
sc.cycles.samples=5 if draft else 56
sc.render.resolution_x=sc.render.resolution_y=740 if draft else 1440
sc.cycles.max_bounces=4
sc.cycles.adaptive_threshold=.05 if draft else .013
sc.view_settings.view_transform='Khronos PBR Neutral'
sc.view_settings.look='None'
sc.view_settings.exposure=-.36
for o in b.col_studio.objects:o.hide_set(True)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.overlay.show_overlays=False
        space.shading.type='SOLID'
        space.shading.color_type='MATERIAL'
        space.shading.show_cavity=True
        space.shading.cavity_type='WORLD'
        space.region_3d.view_perspective='ORTHO'
        space.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion()
        space.region_3d.view_distance=sc.camera.data.ortho_scale*1.49
        space.region_3d.view_location=sc.camera.location+space.region_3d.view_rotation@V((0,0,-6))

def render(view,filename=None):
    camera(view)
    directory=WORK if draft else HERE/'renders'
    directory.mkdir(parents=True,exist_ok=True)
    sc.render.filepath=str(directory/(filename or f'rayquaza_{view}.png'))
    bpy.ops.render.render(write_still=True)


def reset():
    """恢复盘旋静置姿态，避免动作或测试姿态污染源工程及导出绑定姿态。"""
    if rig.animation_data:
        rig.animation_data.action=None
        for track in rig.animation_data.nla_tracks:track.mute=True
    b.reset_pose()
    rig['ik_fk']=0.
    bpy.context.view_layer.update()


def world_rotation(bone,axis,angle):
    """将世界空间旋转轴转换到骨骼局部空间，蛇身各段滚转角保持一致。"""
    local=b.arm.bones[bone].matrix_local.to_3x3().inverted()@axis
    return Quaternion(local.normalized(),radians(angle))


def make_actions():
    """闭合循环待机与飞行，并建立有蓄力、张颌和回收阶段的攻击动作。"""
    animated=['Root','Head','Jaw']+names+[
        'Arm.'+part+'.'+side for side in ['L','R'] for part in ['Upper','Fore','Hand']]
    clips={}
    for name,count in [('Idle',96),('Fly',60),('Attack',72)]:
        reset()
        action=bpy.data.actions.new(name)
        action.use_fake_user=True
        rig.animation_data_create()
        rig.animation_data.action=action
        for f in range(count+1):
            t=f/count
            phase=T*t
            wave=sin(phase)
            attack=sin(pi*t)**4 if name=='Attack' else 0.
            for bone in animated:
                rig.pose.bones[bone].rotation_quaternion=Quaternion()
            # Root 的位移经骨骼局部坐标转换，浮动始终沿世界竖直方向。
            bob=(.18 if name!='Fly' else .27)+(.023 if name=='Idle' else .049 if name=='Fly' else .026)*wave
            rig.pose.bones['Root'].location=b.arm.bones['Root'].matrix_local.to_3x3().inverted()@V((0,0,bob))
            rig.pose.bones['Root'].rotation_quaternion=world_rotation('Root',Z,.75*wave)*world_rotation('Root',X,1.8*wave if name=='Fly' else 1.3*attack)
            for i,bone in enumerate(names):
                amplitude=.24 if name=='Idle' else .78 if name=='Fly' else .30
                q=world_rotation(bone,Z,amplitude*sin(phase-i*.32))
                q=q@world_rotation(bone,X,amplitude*.52*sin(phase-i*.25+.6))
                if name=='Attack':q=q@world_rotation(bone,Z,attack*(.65 if i<4 else -.18))
                rig.pose.bones[bone].rotation_quaternion=q
            rig.pose.bones['Head'].rotation_quaternion=world_rotation('Head',hz,1.4*wave+4.5*attack)@world_rotation('Head',hx,1.3*sin(phase+.3)-7*attack)
            jaw=-9+1.4*wave if name!='Attack' else -9+15*attack
            rig.pose.bones['Jaw'].rotation_quaternion=world_rotation('Jaw',hx,jaw)
            for side,s in [('L',1),('R',-1)]:
                for part,axis,amount in [('Upper',Y,s*(1.8*wave+5*attack)),('Fore',X,2.5*sin(phase+.7)-7*attack),('Hand',X,1.2*sin(phase+.3)-3*attack)]:
                    bone='Arm.'+part+'.'+side
                    rig.pose.bones[bone].rotation_quaternion=world_rotation(bone,axis,amount)
            for bone in animated:
                rig.pose.bones[bone].keyframe_insert('rotation_quaternion',frame=f+1,group=bone)
            rig.pose.bones['Root'].keyframe_insert('location',frame=f+1,group='Root')
        # 分帧烘焙后使用线性插值，导出与 Blender 播放保持一致。
        for slot in action.slots:
            for layer in action.layers:
                for strip in layer.strips:
                    channelbag=strip.channelbag(slot)
                    if channelbag:
                        for curve in channelbag.fcurves:
                            for key in curve.keyframe_points:key.interpolation='LINEAR'
        clips[name]={'frames':count,'duration_s':count/sc.render.fps,'sample_frame':{'Idle':25,'Fly':16,'Attack':37}[name]}
    reset()
    return clips


def validate_source():
    """验收闭合拓扑、正体积、有限坐标、完整归一权重及 IK/FK 零姿态。"""
    report={'parts':len(b.parts),'cage_vertices':0,'cage_faces':0,'centerline_length_m':round(S*(length+1.015),6)}
    for ob in b.parts:
        report['cage_vertices']+=len(ob.data.vertices)
        report['cage_faces']+=len(ob.data.polygons)
        assert ob.matrix_world==Matrix.Identity(4),ob.name
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        assert all(e.is_manifold for e in bm.edges),ob.name+' · 非流形边'
        assert all(f.calc_area()>1e-12 for f in bm.faces),ob.name+' · 零面积面'
        assert bm.calc_volume(signed=True)>0,ob.name+' · 法线方向'
        bm.free()
        assert ob.data.uv_layers.active,ob.name+' · UV'
        for vertex in ob.data.vertices:
            assert all(math.isfinite(x) for x in vertex.co),ob.name
            total=0.
            for group in vertex.groups:
                bone=ob.vertex_groups[group.group].name
                assert bone in b.arm.bones and b.arm.bones[bone].use_deform,(ob.name,bone)
                total+=group.weight
            assert abs(total-1)<2e-6,(ob.name,vertex.index,total)
    reset()
    deps=bpy.context.evaluated_depsgraph_get()
    coords=[]
    for ob in b.parts:
        ev=ob.evaluated_get(deps)
        mesh=ev.to_mesh()
        coords.extend(v.co.copy() for v in mesh.vertices)
        ev.to_mesh_clear()
    lo=[min(p[i] for p in coords) for i in range(3)]
    hi=[max(p[i] for p in coords) for i in range(3)]
    assert abs(lo[2])<2e-5 and abs(hi[2]-lo[2]-7)<2e-5,(lo,hi)
    report['size_m']=[hi[i]-lo[i] for i in range(3)]
    report['floor_z_m']=lo[2]
    fk={pb.name:pb.matrix.copy() for pb in rig.pose.bones if pb.bone.use_deform}
    rig['ik_fk']=1.
    rig.update_tag()
    bpy.context.view_layer.update()
    maximum=max(max(abs(pb.matrix[i][j]-fk[pb.name][i][j]) for i in range(4) for j in range(4)) for pb in rig.pose.bones if pb.bone.use_deform)
    assert maximum<.002,('IK/FK 零姿态误差',maximum)
    report['ik_fk_rest_matrix_error']=maximum
    reset()
    report['deform_bones']=[bone.name for bone in b.arm.bones if bone.use_deform]
    report['control_bones']=[bone.name for bone in b.arm.bones if not bone.use_deform]
    print('SOURCE_VALIDATED',json.dumps(report,ensure_ascii=False))
    return report


def export_asset():
    """在导出集合内求值细分并合并网格；源控制笼与蒙皮骨架继续独立可编辑。"""
    reset()
    collection=bpy.data.collections.new('导出 · Rayquaza')
    sc.collection.children.link(collection)
    deps=bpy.context.evaluated_depsgraph_get()
    copies=[]
    for source in b.parts:
        ob=source.copy()
        ob.data=bpy.data.meshes.new_from_object(source.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps)
        ob.modifiers.clear()
        armature=ob.modifiers.new('Armature','ARMATURE')
        armature.object=rig
        collection.objects.link(ob)
        copies.append(ob)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in copies:ob.select_set(True)
    bpy.context.view_layer.objects.active=copies[0]
    bpy.ops.object.join()
    mesh=copies[0]
    mesh.name='Rayquaza.Model'
    # 相同材质槽只保留一份，降低运行时材质 primitive 数。
    materials=list(mesh.data.materials)
    unique=list(dict.fromkeys(materials))
    indices=[unique.index(materials[p.material_index]) for p in mesh.data.polygons]
    mesh.data.materials.clear()
    for material in unique:mesh.data.materials.append(material)
    for polygon,index in zip(mesh.data.polygons,indices):polygon.material_index=index
    # Catmull-Clark 求值会产生 1.0000001 一类浮点权重；导出阶段统一归一化全部权重。
    bm=bmesh.new()
    bm.from_mesh(mesh.data)
    deform=bm.verts.layers.deform.active
    assert deform is not None
    for vertex in bm.verts:
        weights=vertex[deform]
        total=math.fsum(weights.values())
        assert total>0
        for index in list(weights.keys()):weights[index]=weights[index]/total
    bm.to_mesh(mesh.data)
    bm.free()
    assert not mesh.data.validate(clean_customdata=False),'导出网格验收失败'
    mesh.data.calc_loop_triangles()
    stats={'mesh_objects':1,'vertices':len(mesh.data.vertices),'triangles':len(mesh.data.loop_triangles),'materials':len(unique)}
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    # 当前动作以 FK 编写，导出期间停用 IK 约束；控制器在源工程里照常保留。
    constraints=[constraint for bone in rig.pose.bones for constraint in bone.constraints]
    muted=[constraint.mute for constraint in constraints]
    for constraint in constraints:constraint.mute=True
    bpy.ops.export_scene.gltf(filepath=str(HERE/'rayquaza.glb'),export_format='GLB',use_selection=True,
        export_apply=False,export_yup=True,export_cameras=False,export_lights=False,
        export_extras=False,export_materials='EXPORT',export_normals=True,export_texcoords=True,
        export_skins=True,export_def_bones=True,export_all_influences=False,export_influence_nb=4,
        export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,
        export_force_sampling=True,export_anim_slide_to_zero=True,export_morph=False)
    for constraint,value in zip(constraints,muted):constraint.mute=value
    data=mesh.data
    bpy.data.objects.remove(mesh,do_unlink=True)
    bpy.data.meshes.remove(data)
    bpy.data.collections.remove(collection)
    reset()
    print('GLB_EXPORTED',stats)
    return stats


def configure_viewport():
    """源工程打开后直接展示完整模型，棚拍对象和控制器不遮挡造型。"""
    camera('hero')
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.shading.type='MATERIAL'
            space.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion()
            space.region_3d.view_distance=sc.camera.data.ortho_scale*1.49
            space.region_3d.view_location=sc.camera.location+space.region_3d.view_rotation@V((0,0,-6))
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=rig
    sc.frame_start=1
    sc.frame_end=97
    sc.frame_set(1)


def main():
    """完成构建、严格验收和正式交付；草稿模式只用于指定视图的试渲染。"""
    views=next((a.split('=',1)[1].split(',') for a in sys.argv if a.startswith('--views=')),None)
    if draft:
        for view in views or []:render(view)
        return
    clips=make_actions()
    source=validate_source()
    exported=export_asset()
    reset()
    configure_viewport()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'rayquaza.blend'),compress=True)
    if '--build-only' not in sys.argv:
        for view in views or ['hero','front','side','back','top','face']:render(view)
        for name,clip in clips.items():
            reset()
            rig.animation_data.action=bpy.data.actions[name]
            rig.animation_data.action_slot=bpy.data.actions[name].slots[0]
            sc.frame_set(clip['sample_frame'])
            render('hero','rayquaza_action_'+name.lower()+'.png')
        reset()
        # 以 IK 控制器测试头、尾和双腕，再保存一张可视的摆姿验收图。
        rig['ik_fk']=1.
        for bone,delta in [('IK.Head',(-.04,-.04,.075)),('IK.Tail',(.06,0,.035)),('IK.Arm.L',(.015,-.025,.025)),('IK.Arm.R',(-.015,-.025,.025))]:
            rig.pose.bones[bone].location=b.arm.bones[bone].matrix_local.to_3x3().inverted()@V(delta)
        rig.update_tag()
        bpy.context.view_layer.update()
        render('hero','rayquaza_rig.png')
    reset()
    configure_viewport()
    meta={'number':384,'cn':'烈空坐','en':'Rayquaza','form':'普通形态','units':'meters',
        'height_reference':'按项目规范：静置盘旋模型总高 7 米，最低点 z=0；中心线长度单独记录',
        'blend':'rayquaza.blend','glb':'rayquaza.glb','preview':'renders/rayquaza_hero.png',
        'fps':sc.render.fps,'actions':clips,'source':source,'export':exported,
        'references':['https://pokedex.pokemon.cn/play/pokedex/0384'],
        'status':'独立建模资产'}
    (HERE/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('RAYQUAZA_COMPLETE')


if __name__=='__main__':main()

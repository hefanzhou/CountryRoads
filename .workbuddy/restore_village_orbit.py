# -*- coding: utf-8 -*-
"""Non-destructive visual treatment of the existing village, calibrated to the reference film."""
import bpy, sys, math, random
from pathlib import Path
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.noise import noise_vector, fractal
from math import sin, cos, pi, exp, sqrt, hypot

WORK = Path(__file__).resolve().parent
BASE = WORK.parent
scene = bpy.context.scene
R = random.Random(626127)

def color(code):
    rgb = [int(code[i:i+2], 16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x < .04045 else ((x+.055)/1.055)**2.4 for x in rgb)+(1,)

def coll(name, parent=None):
    c=bpy.data.collections.new(name); (parent or scene.collection).children.link(c); return c

paint=coll('10 · 视频还原｜插画场景补充')
mount=coll('远山 · 层叠山脊与林带',paint)
plant=coll('植被 · 稻穗、草边与坡地林木',paint)
detail=coll('生活 · 晒谷、农作、旧物',paint)
road=coll('近景 · 土路、木桥与水岸',paint)
rig=coll('11 · 视频还原｜推镜与光照')

def look(name, palette, scale=1., rough=.9, bump=.0, lighting=False):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes=True; m.diffuse_color=color(palette[len(palette)//2]); n=m.node_tree.nodes; l=m.node_tree.links; n.clear()
    def node(t,x,y):
        a=n.new(t); a.location=(x,y); return a
    g=node('ShaderNodeNewGeometry',-850,100)
    a=node('ShaderNodeTexNoise',-650,155); a.inputs['Scale'].default_value=scale; a.inputs['Detail'].default_value=3; a.inputs['Roughness'].default_value=.64; a.inputs['Distortion'].default_value=.18
    b=node('ShaderNodeTexNoise',-650,-100); b.inputs['Scale'].default_value=scale*7.8; b.inputs['Detail'].default_value=2
    for t in (a,b): l.new(g.outputs['Position'],t.inputs['Vector'])
    mix=node('ShaderNodeMixRGB',-403,125); mix.inputs[0].default_value=.24; l.new(a.outputs['Fac'],mix.inputs[1]); l.new(b.outputs['Fac'],mix.inputs[2]);
    ramp=node('ShaderNodeValToRGB',-202,114); l.new(mix.outputs[0],ramp.inputs[0]); cr=ramp.color_ramp; cr.elements[0].position=.20; cr.elements[-1].position=.81
    for i,s in enumerate(palette):
        e=cr.elements[0] if i==0 else cr.elements[-1] if i==len(palette)-1 else cr.elements.new(.20+.61*i/(len(palette)-1)); e.color=color(s)
    bs=node('ShaderNodeBsdfPrincipled',95,100); bs.inputs['Roughness'].default_value=rough; l.new(ramp.outputs[0],bs.inputs['Base Color'])
    if rough>.65:
        l.new(ramp.outputs[0],bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value=.24
    if bump:
        q=node('ShaderNodeBump',-124,-130); q.inputs['Strength'].default_value=.18; q.inputs['Distance'].default_value=bump; l.new(b.outputs['Fac'],q.inputs['Height']); l.new(q.outputs['Normal'],bs.inputs['Normal'])
    out=node('ShaderNodeOutputMaterial',400,100)
    if lighting:
        em=node('ShaderNodeEmission',90,290); l.new(ramp.outputs[0],em.inputs['Color']); em.inputs['Strength'].default_value=1; l.new(em.outputs[0],out.inputs['Surface'])
    else: l.new(bs.outputs[0],out.inputs['Surface'])
    return m

M={}
def lk(key, colors, scale=1, rough=.9, bump=0, unlit=False):
    M[key]=look('插画 | '+key,colors.split(),scale,rough,bump,unlit); return M[key]

palettes={
 '地表 | 浅苔与野草':('718b57 9aab61 c5cb7f',.31,.12), '后山 | 林下草土':('536b48 809961 a6b572',.16,.1),
 '道路 | 夯土':('b1956d d5b985 e7ce9f',.41,.08), '道路 | 草土路肩':('88965d b1a26b ccb788',.67,.08),
 '道路 | 浅车辙':('a88c62 c9aa7d dec698',.78,.05), '院坝 | 细砂与夯土':('a58e70 d4ba90 ead1a4',.57,.07),
 '田坎 | 泥土切面':('78684a 9d8b61 c4ad78',.93,.09), '田埂 | 草脊':('796e44 9c9e58 b8bd70',.81,.07),
 '坡耕地 | 干土':('aa7d41 cfa256 e5b86b',.66,.1), '一级旱地 | 沙壤土':('aba369 c4bb78 ddcb86',.72,.1),
 '寨址 | 平顶黄土':('be8b51 d8aa68 eac58a',.40,.10), '寨址 | 坡肩黄土':('815a34 a87847 d0a66d',.53,.17),
 '建筑 | 深色梁柱':('493727 6b533a 947553',1.7,.05), '建筑 | 门窗木料':('51412f 7a603f a28661',2.1,.03),
 '建筑 | 门窗内影':('261e16 453728 685139',2.9,.04), '灰瓦 | 瓦脊收边':('373e40 525b5b 7c8075',2.1,.07),
 '水岸 | 湿泥':('5d6247 7d8253 a7a477',.98,.09), '院落 | 青石':('646356 98988a c4bca5',.81,.07)
}
for i,cs in enumerate(('718e4d 9cac60 c4c675','708f52 a0b467 c4c983','819553 a6b965 d0cd81','799957 a3b76b c8cd7c','63894e 91a85e b8c279','7d9d51 a7b965 d7ce81'),1): palettes[f'稻田 | 色阶 {i}']=(cs,.35,.065)
for i,cs in enumerate(('444b4a 616864 89897c','494b47 6a6d65 919184','4c514e 70736b 919387','3d484a 5b6563 7f8981','4c4943 69665b 908575','414b52 5e6871 7a8285'),1): palettes[f'灰瓦 | {i}']=(cs,1.55,.05)
for i,cs in enumerate(('a97d4e c9a678 e6c6a0','9b724d bd996f e0bd91','a19374 c2af89 e3cfac','9f784e c5a077 e7c79a'),1): palettes[f'民居 | 灰泥 {i}']=(cs,.61,.07)
for i,cs in enumerate(('a77b36 d0a14e e9c578','ab8240 d7af61 edcb80','af843b d4a755 eac879'),1): palettes[f'坡地作物 | 谷金 {i}']=(cs,1.05,.07)
for i,cs in enumerate(('4a6846 698a4d 9aab65','57734e 769657 a7b976','66864d 8a9e58 b0be72','486952 6a8d60 9daf76','516d46 779152 a3ae63','5c7851 8fa36e b6bd8c','5c794c 819957 aeb972','6b8449 8ea15c b7be78'),1): palettes[f'林木 | 叶冠 {i}']=(cs,.81,.05)
for name,(cs,scale,bump) in palettes.items():
    if name in bpy.data.materials: look(name,cs.split(),scale,.90,bump)
for nm,cs in [('稻苗 | 青绿','718947 97ab57 b2bc68'),('稻苗 | 浅绿','89984e a7b566 c2ca7d'),('稻苗 | 深绿','5b7943 77964e a2b36c')]: look(nm,cs.split(),1.6,.9,.025)
for i,cs in enumerate(['456c42 688a4e 96a667','587b42 7e984a a3b467','6e8a46 9daf55 bec06d','7e984b a6b761 c8cb81','948b42 b9aa53 d3c779']): lk('稻叶'+str(i),cs,2.9)
for i,cs in enumerate(['9d8b3d c0ac52 d8c573','a59448 c8b55c e0ce81','8c853c b2a551 d2c477']): lk('稻穗'+str(i),cs,3.2)
lk('田埂短草','536f3e 819950 a5b46b',2.1); lk('河边芦苇','466a4b 6e905d 9cac67',1.9); lk('蒲棒','785837 967348 b38f58',2.3)
lk('竹器','8a643c b48853 d7ad70',3.1,.93,.05); lk('竹器箍','59422e 88613b b48552',3.1); lk('旧工具木柄','62472a 97714a c5a276',4)
lk('高处远岭','7b9ca2 91afb0 afc3bc c2d1c7',.029,unlit=True); lk('远山','718f85 8fa99a aebcac b7c6b4',.041,unlit=True)
lk('中景绿山','456953 6f8c60 8ba16d aeba81',.071,.97,.12); lk('近山草地','4f6f4c 7c945d a6b572',.105,.96,.11)
lk('石阶','77786c 9d9d8d c5bda4',1.24,.94,.08); lk('碎石','8f7c5c b5a181 d7c09b',1.21,.91,.08)
lk('砂土浅径','bd9c6c dabf92 f0d9a8',.74,.94,.08); lk('晒坝沙土','b79a70 dcc194 ebd2a9',.58,.96,.085)
lk('晒铺谷粒','ac8232 d9ad56 e6c472',3.2,.93,.08); lk('谷粒浅黄','d2a449 e6c06c f3d28a',3.8); lk('新谷深黄','a88138 c49649 e3b965',2.5)
lk('云映水色','558d90 77a9ab a5c6bd c7d9cb',.39,.27,.18); lk('沟渠青水','6b8c7c 8faaa0 b4c5b8',.57,.26,.09)
for k,c in {'肤色':'ad7850 cc9b6d e4bc8e','乌发':'2f3027 444331 685c46','草帽':'a38347 c3a063 e1bd78','靛蓝':'34525f 587a87 82939b','石青':'466468 698982 97ac9e','土红':'8a4639 b96550 d18470','藕粉':'9b6371 b9818b d0a6a5','布黄':'a6803f cca65f e2c37d','灰裤':'3b423d 535d59 737a6b','旧白布':'a9a490 c5bfa6 e3dbc2','鞋':'322b22 4b3c2e 6d5b46','鸡羽':'a7592a be7336 dba661','深羽':'594134 795340 9c7451','锈红铁':'7b3928 a0503e bb6b53','轮胎':'333735 484c43 64685a','金属':'676958 8e907b b1ae94'}.items(): lk(k,c,3.2)

water=[o for o in scene.objects if o.name.endswith(' · 水面')]
if water:
    m=water[0].data.materials[0]; bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); bs.inputs['Roughness'].default_value=.31; bs.inputs['Metallic'].default_value=.02
    r=next(n for n in m.node_tree.nodes if n.type=='VALTORGB').color_ramp
    for i,(p,v) in enumerate(((0,'a0b49a'),(.32,'78a8a2'),(1,'528995'))): r.elements[i].position=p; r.elements[i].color=color(v)
    bs.inputs['Emission Color'].default_value=color('84a9a3'); bs.inputs['Emission Strength'].default_value=.22
for o in scene.objects:
    if o.name.startswith(('灌溉沟 · 水槽','放水口 · 水槽')): o.data.materials[0]=M['沟渠青水']

class Mesh:
    def __init__(self): self.v=[]; self.f=[]; self.mi=[]
    def add(self,v,f,m=0):
        i=len(self.v); self.v.extend(v); self.f.extend(tuple(j+i for j in p) for p in f); self.mi.extend([m]*len(f) if isinstance(m,int) else m)
    def out(self,name,c,ma,smooth=False):
        if not self.f: return None
        data=bpy.data.meshes.new(name); data.from_pydata(self.v,[],self.f); data.update(); o=bpy.data.objects.new(name,data); c.objects.link(o)
        for m in ma: data.materials.append(m)
        for p,i in zip(data.polygons,self.mi): p.material_index=i; p.use_smooth=smooth
        return o
    def box(self,center,dim,m=0,ang=0):
        x,y,z=center; a,b,c=[d/2 for d in dim]; cs=cos(ang); sn=sin(ang)
        self.add([(x+u*cs-v*sn,y+u*sn+v*cs,z+w) for w in (-c,c) for u,v in ((-a,-b),(a,-b),(a,b),(-a,b))],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def tube(self,a,b,r,rt=None,n=7,m=0):
        a,b=Vector(a),Vector(b); d=b-a
        if d.length < 1e-6: return
        d.normalize(); u=d.cross(Vector((.21,.89,.37))).normalized(); v=d.cross(u); rt=r if rt is None else rt
        vv=[tuple(c+(u*cos(2*pi*k/n)+v*sin(2*pi*k/n))*rad) for c,rad in ((a,r),(b,rt)) for k in range(n)]
        self.add(vv,[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))],m)
    def oval(self,ctr,dim,m=0,rot=None,n=8):
        ctr=Vector(ctr); rot=rot or Quaternion(); vv=[]
        for k in range(1,6):
            a=pi*k/6
            for j in range(n):
                t=2*pi*j/n; p=Vector((dim[0]*sin(a)*cos(t),dim[1]*sin(a)*sin(t),dim[2]*cos(a))); vv.append(tuple(ctr+rot@p))
        vv.extend([tuple(ctr+rot@Vector((0,0,dim[2]))),tuple(ctr+rot@Vector((0,0,-dim[2])))])
        f=[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(4) for j in range(n)]+[(5*n,j,(j+1)%n) for j in range(n)]+[(5*n+1,4*n+(j+1)%n,4*n+j) for j in range(n)]
        self.add(vv,f,m)
    def rings(self,c,rings,m=0,n=12):
        x,y,z=c; vv=[(x+r*cos(2*pi*k/n),y+r*sin(2*pi*k/n),z+h) for h,r in rings for k in range(n)]
        self.add(vv,[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(rings)-1) for k in range(n)]+[tuple(reversed(range(n)))],m)

def bvh(oo):
    vv=[]; ff=[]
    for o in oo:
        n=len(vv); vv.extend(o.matrix_world@v.co for v in o.data.vertices); ff.extend(tuple(n+i for i in p.vertices) for p in o.data.polygons)
    return BVHTree.FromPolygons(vv,ff,epsilon=.00003)
base=bvh([o for o in scene.objects if o.type=='MESH' and o.name.startswith(('连续地形','村落台地','院坝 ·','稻田 ·','二级稻田','三级稻田','四级稻田','一级旱地','田埂 ·','绕山泥土公路','进村路','穿过田野'))])
land=bvh([scene.objects['连续地形 · 后山与塘口']]);
def height(x,y,tree=base,default=0):
    p,*_=tree.ray_cast((x,y,65),(0,0,-1),120); return p.z if p is not None else default

def waved(x,y,scale=.08): return fractal(Vector((x*scale,y*scale,3.71)),1.,2.,3)
def hills(x,y,peaks,z0):
    return z0+sum(h*exp(-((x-a)/wx)**2-((y-b)/wy)**2) for a,b,h,wx,wy in peaks)+waved(x,y,.044)*3.6

def grid(name,xs,ys,step,fn,mat,smooth=True):
    p=Mesh(); nx=math.ceil((xs[1]-xs[0])/step); ny=math.ceil((ys[1]-ys[0])/step)
    for ix in range(nx+1):
        x=xs[0]+(xs[1]-xs[0])*ix/nx
        for iy in range(ny+1):
            y=ys[0]+(ys[1]-ys[0])*iy/ny; p.v.append((x,y,fn(x,y)))
    n=ny+1; p.f=[(k,k+n,k+n+1,k+1) for i in range(nx) for j in range(ny) for k in [i*n+j]]; p.mi=[0]*len(p.f)
    return p.out(name,mount,[mat],smooth)

near=[(163,-91,24,28,49),(171,86,24,33,39),(178,12,20,33,41),(175,134,18,37,36),(139,116,16,27,27),(164,-162,30,44,57),(213,51,13,42,49)]
mid=[(251,-200,44,50,85),(245,-104,33,66,55),(265,2,34,63,61),(265,78,22,46,52),(271,162,42,58,70),(289,260,47,66,93)]
far=[(437,-300,49,62,105),(418,-173,55,69,98),(425,-41,56,83,90),(447,111,59,93,101),(483,250,62,89,107),(427,377,56,86,110)]
from mathutils.kdtree import KDTree
terrain=scene.objects['连续地形 · 后山与塘口']; counts={}
for p in terrain.data.polygons:
    for key in p.edge_keys: counts[key]=1+counts.get(key,0)
border_ids={j for pair,n in counts.items() if n==1 for j in pair}; border=[]
for i in border_ids:
    v=terrain.matrix_world@terrain.data.vertices[i].co
    if v.x>44: border.append(v)
kdt=KDTree(len(border))
for i,v in enumerate(border): kdt.insert((v.x,v.y,0),i)
kdt.balance()
def near_z(x,y):
    z=hills(x,y,near,-6.8); g=height(x,y,land,None)
    if g is not None: return min(g-.72,z)
    _,i,dist=kdt.find((x,y,0)); t=max(0,min(1,dist/29)); t=t*t*(3-2*t)
    return (border[i].z-.72)*(1-t)+z*t
ng=grid('近山 · 原村地势延展',(25,238),(-280,222),1.7,near_z,M['近山草地'])
grid('中景 · 绿色林岭',(161,344),(-410,405),4.2,lambda x,y:hills(x,y,mid,-8),M['中景绿山'])
grid('远景 · 青灰山岭',(303,524),(-570,570),5.8,lambda x,y:hills(x,y,far,-9),M['远山'])
grid('最远 · 淡青山岭',(460,650),(-680,865),8.5,lambda x,y:hills(x,y,[(566,-440,73,85,170),(546,-144,67,79,115),(560,58,59,87,140),(560,269,64,84,110),(570,500,70,85,130),(634,745,47,125,120)],-11),M['高处远岭'])
grid('侧景 · 坡脚林地衔接',(72,258),(102,365),2.6,lambda x,y:hills(x,y,[(144,177,21,41,56),(128,232,27,42,59),(177,255,32,59,64),(226,216,22,63,71)],-8.1),M['中景绿山'])

# Local hill canopy built from instances of the original editable tree prototypes.
proto=[o.data for o in scene.objects if o.name.startswith('阔叶树 ·')]
for i in range(1680):
    x=R.uniform(66,264); y=R.uniform(-195,199); local=height(x,y,land,None)
    if local is not None:
        if x<135 or (x<151 and -24<y<99) or hypot(x-125,y-17.4)<23: continue
        z=local
    else:
        z=near_z(x,y) if x<238 else hills(x,y,mid,-8)
    if z<1.1 or waved(x,y,.076)<-.11 or (x<141 and -40<y<92 and local is None): continue
    o=bpy.data.objects.new('后山群植 · %03d'%i,R.choice(proto)); plant.objects.link(o); o.location=(x,y,z-.17); s=R.uniform(.68,1.65); o.scale=(s*R.uniform(.98,1.38),s*R.uniform(.97,1.37),s*R.uniform(.75,1.14)); o.rotation_euler.z=R.random()*2*pi
for o in list(scene.objects):
    if o.name.startswith(('大桉树 ·','竹丛 · u103')):
        o.scale.x*=1.21; o.scale.y*=1.21

# Repaint the real editable terrain, then grow blades mesh-by-mesh on the original rice plots.
leafm=[M['稻叶'+str(i)] for i in range(5)]+[M['稻穗'+str(i)] for i in range(3)]
def blade(p,x,y,z,h,w,a,bend,m):
    xx,yy=cos(a),sin(a); u,v=-yy*w,xx*w
    p.add([(x-u*.55,y-v*.55,z),(x+u*.55,y+v*.55,z),(x+xx*bend*.28+u,y+yy*bend*.28+v,z+h*.57),(x+xx*bend*.28-u,y+yy*bend*.28-v,z+h*.57),(x+xx*bend,y+yy*bend,z+h)],[(0,1,2,3),(3,2,4)],m)

def rice(p,x,y,z,hh,grain=False):
    tint=R.choices(range(5),[18,27,24,23,8])[0]; a=R.random()*2*pi
    for j in range(6):
        ang=a+j*2.399+R.uniform(-.16,.16); h=hh*R.uniform(.58,1.14); k=R.randrange(5) if j==0 else tint
        blade(p,x+R.uniform(-.07,.07),y+R.uniform(-.07,.07),z,h,R.uniform(.016,.033),ang,R.uniform(.17,.50)*h,k)
    if grain:
        for j in range(2):
            ang=a+j*2.40; f=R.uniform(.86,1.09)*hh; dx=cos(ang)*f; dy=sin(ang)*f
            a0=(x+dx*.06,y+dy*.06,z+f*.67); b0=(x+dx*.19,y+dy*.19,z+f*.91); c0=(x+dx*.32,y+dy*.32,z+f*.85)
            p.tube((x,y,z+.04),a0,.016,.014,4,tint); p.tube(a0,b0,.015,.009,4,5+j); p.tube(b0,c0,.015,.009,4,5+j)
            for k in range(3):
                t=k/3; q=Vector(b0).lerp(Vector(c0),t); h=.027*(1-t*.45); p.tube(q,q+Vector((dx*.10,dy*.10,-.034)),h,h*.55,4,5+R.randrange(3))

for ob in list(scene.objects):
    if not ob.name.startswith(('二级稻田 ·','三级稻田 ·','四级稻田 ·')): continue
    otree=bvh([ob]); vs=[ob.matrix_world@Vector(v) for v in ob.bound_box]; x0,y0=[min(v[k] for v in vs) for k in (0,1)]; x1,y1=[max(v[k] for v in vs) for k in (0,1)]; p=Mesh(); step=.48 if x0>-30 else .66
    for i in range(int((x1-x0-.48)/step)):
        for j in range(int((y1-y0-.48)/step)):
            x=x0+.26+step*i+R.uniform(0,.33); y=y0+.26+step*j+R.uniform(0,.33)
            if R.random()<.055 or (19.7<x<27 and 20<y<38.2) or (x>23 and -33<y<-16) or (x>23 and -15<y<-13): continue
            if (x<6 and (abs(y+15.6)<.47 or abs(y-10.3)<.41)) or (abs(x+14)<.42 and -30.4<y<10.5): continue
            z=height(x,y,otree,None)
            if z is None or z<1.98 and x>11 or abs(height(x,y)-z)>.06: continue
            rice(p,x,y,z+.015,R.uniform(.54,.92)*(1.08 if y<12 else .87), R.random()<.24)
    o=p.out('手绘稻浪 · '+ob.name.split(' · ')[-1],plant,leafm)
    if o: o['源田块']=ob.name
for o in scene.objects:
    if o.name.startswith('稻苗行 ·'): o.hide_render=True; o.hide_set(True)

# Grow a low blend over the engineering edges of the original second-tier footpaths.
for ob in list(scene.objects):
    if not ob.name.startswith(('田埂 ·','进村路 · 路肩')): continue
    vs=[ob.matrix_world@Vector(v) for v in ob.bound_box]; x0,y0=[min(v[k] for v in vs) for k in (0,1)]; x1,y1=[max(v[k] for v in vs) for k in (0,1)]
    lt=bvh([ob]); p=Mesh()
    for j in range(min(1050,int((x1-x0)*(y1-y0)*13))):
        x=R.uniform(x0,x1); y=R.uniform(y0,y1); z=height(x,y,lt,None)
        if z is None or (x>22 and -33<y<-16) or (abs(x-24.5)<1 and -22<y<-11): continue
        for k in range(R.randrange(4,8)):
            a=R.random()*2*pi; h=R.uniform(.11,.40); blade(p,x+R.uniform(-.09,.09),y+R.uniform(-.09,.09),z,h,R.uniform(.017,.04),a,h*.43,k%2)
    p.out('草埂软边 · '+ob.name.split(' · ')[-1],plant,[M['田埂短草'],M['稻叶3']])

# Recessed earthen yard and organic track blends in front of the existing southern dwelling.
def patch(name,poly,mat,offset=.05):
    p=Mesh(); cx=sum(a for a,b in poly)/len(poly); cy=sum(b for a,b in poly)/len(poly); n=len(poly); rings=5
    p.v=[(cx,cy,height(cx,cy)+offset)]
    for j in range(1,rings+1):
        for x,y in poly:
            u=cx+(x-cx)*j/rings; v=cy+(y-cy)*j/rings; p.v.append((u,v,height(u,v)+offset))
    p.f=[(0,i+1,(i+1)%n+1) for i in range(n)]+[(1+j*n+i,1+(j+1)*n+i,1+(j+1)*n+(i+1)%n,1+j*n+(i+1)%n) for j in range(rings-1) for i in range(n)]; p.mi=[0]*len(p.f)
    return p.out(name,road,[mat],True)

yard_poly=[(22.2,-24),(23.0,-27.5),(24.8,-31.4),(26.5,-32.8),(30.0,-33.0),(32.1,-31.5),(31.7,-23.3),(31.4,-19.2),(30.3,-16.7),(27.4,-16.4),(25.5,-17.9),(24.4,-19.6),(23.1,-21.8)]
patch('临田晒坝 · 11 号民居门前',yard_poly,M['晒坝沙土'],.087)

def bank_y(x): return -33.3+((min(x,24)-5)*-.042 if x>5 else .014*(x-5))-.41*sin(x*.093)-max(x-22,0)*.68
def bank_grade(x,y):
    d=y-bank_y(x); g=height(x,y,land,None)
    if g is None: g=-.82
    a=max(0,min(1,(d+3.85)/2.2)); a=a*a*(3-2*a)
    b=max(0,min(1,(d-.9)/2.25)); b=b*b*(3-2*b)
    return ((-.82+3.10*a)*(1-b)+g*b)+.018*sin(x*.57)

p=Mesh(); n=23; xs=[-78+i*.60 for i in range(185)]
for x in xs:
    for i in range(n):
        d=-4.95+i*.39; y=bank_y(x)+d; p.v.append((x,y,bank_grade(x,y)))
for i in range(len(xs)-1):
    for j in range(n-1):
        k=i*n+j; d=-4.95+(j+.5)*.39; p.f.append((k,k+n,k+n+1,k+1)); p.mi.append(1 if -1.48<d<1.2 else 0 if d>-2.35 else 2)
p.out('堰塘沿岸村道 · 连续草肩与土坡',road,[bpy.data.materials['道路 | 草土路肩'],M['砂土浅径'],bpy.data.materials['水岸 | 湿泥']],True)

def polyline(pts,step):
    xy=[]
    for a,b in zip(pts,pts[1:]):
        a,b=Vector(a),Vector(b); n=math.ceil((b-a).length/step); xy.extend(a.lerp(b,t/n) for t in range(n))
    xy.append(Vector(pts[-1])); return xy

def ribbon(name,pts,width,mat,zoff=.08):
    p=Mesh(); xy=polyline(pts,.28)
    for i,c in enumerate(xy):
        d=(xy[min(i+1,len(xy)-1)]-xy[max(0,i-1)]).normalized(); side=Vector((-d.y,d.x)); w=width*.5*(1+R.uniform(-.11,.10));
        for q in (-1,-.52,0,.52,1):
            v=c+side*q*w; p.v.append((v.x,v.y,height(v.x,v.y)+zoff+.035*(1-q*q)))
    p.f=[(i*5+j,i*5+j+1,(i+1)*5+j+1,(i+1)*5+j) for i in range(len(xy)-1) for j in range(4)]; p.mi=[0]*len(p.f)
    return p.out(name,road,[mat],True)

ribbon('晒坝小径 · 接村边路',[(18,-32.6),(20.1,-32.0),(21.7,-30.2),(22.7,-26.8),(22.2,-23.5),(23.8,-21.1),(24.2,-18.2),(25.1,-15.6),(28.1,-12)],1.03,M['砂土浅径'],.08)
for o in scene.objects:
    if o.type=='MESH' and o.name.startswith('进村路 · 浅车辙'):
        o.data.materials[0]=bpy.data.materials['道路 | 草土路肩']
ribbon('细田埂 · 横向串田',[(-45,-15),(-28.2,-14.8),(-15,-15.4),(-2,-15.7),(5.83,-15.45)],.69,M['砂土浅径'])
ribbon('细田埂 · 纵向串田',[(-14,-30.4),(-13.7,-24),(-13.8,-15.4),(-14.1,-6.2),(-14.8,7),(-15.2,10.5)],.57,M['砂土浅径'])
ribbon('细田埂 · 北侧分田',[(-32,10.9),(-20,10.2),(-8.3,10.6),(5.88,9.8)],.62,M['砂土浅径'])
# Recolor and interleave small pebble/grass marks on the shore track; geometry stays editable.
p=Mesh()
for j in range(1170):
    x=R.uniform(-57,30); d=R.uniform(-1.65,1.63)
    if abs(d)>.94 or R.random()<.30:
        y=bank_y(x)+d; zz=bank_grade(x,y)+.027
        p.oval((x,y,zz),(R.uniform(.034,.135),R.uniform(.024,.096),R.uniform(.011,.040)),j%2,n=5)
p.out('村道碎石 · 泥土路的斑驳细节',road,[M['碎石'],M['石阶']],True)

wood=M['旧工具木柄']; p=Mesh()
for yy in (-15.45,9.8,-25.8):
    zz=max(height(5.8,yy),height(8.65,yy))+.042
    for j in range(10): p.box((5.75+j*.30,yy+.018*sin(j*2.3),zz+R.uniform(-.016,.016)),(.302,.87,.09),j%2,.016*sin(j))
    for s in (-1,1): p.box((7.08,yy+s*.31,zz-.072),(3.11,.08,.11),1)
p.out('木板桥 · 跨主灌溉沟',road,[wood,M['竹器箍']])
# Shore steps run down the exposed northern bank toward the main pond surface.
p=Mesh()
for i in range(10):
    x=13.8+.15*i; y=bank_y(x)-1.42-.27*i; z=max(-.64,bank_grade(x,y)+.065)
    p.box((x,y,z),(1.74+R.uniform(-.14,.16),.31,.19),i%2,.14)
p.out('堰塘石阶 · 沿岸下水',road,[M['石阶'],M['碎石']])

p=Mesh(); g=Mesh();
for i in range(2850):
    s=R.random();
    if s<.52:
        x=R.uniform(-55,31); d=R.uniform(-3.62,-1.49) if R.random()<.73 else R.uniform(1.12,1.77); y=bank_y(x)+d; z=bank_grade(x,y)
        if 13.1<x<16.1 and d<-1.23: continue
    else:
        if s<.77: x=R.choice([5.62,7.73])+R.gauss(0,.18); y=R.uniform(-31,35)
        else: x=R.uniform(9,26); y=R.uniform(-32,5)
        z=height(x,y,land,None)
        if z is None or (23<x<31 and -33<y<-16) or height(x,y)-z>.27: continue
    if z<-.65: continue
    for k in range(R.randrange(3,7)):
        h=R.uniform(.17,.53)*(1.4 if s<.45 else .9); a=R.random()*2*pi; blade(p,x+R.uniform(-.13,.13),y+R.uniform(-.15,.15),z+.014,h,R.uniform(.02,.044),a,h*R.uniform(.2,.72),0 if s>.45 else 1)
    if s<.37 and R.random()<.16:
        zz=R.uniform(.52,1.15); xx=x+R.uniform(-.22,.22); yy=y+R.uniform(-.2,.2); g.tube((x,y,z),(xx,yy,z+zz),.013,.011,5,0); g.tube((xx,yy,z+zz-.16),(xx,yy,z+zz),.032,.024,6,1)
p.out('溪岸野草 · 随水边渐密',plant,[M['田埂短草'],M['河边芦苇']]); g.out('蒲草 · 主塘水边',plant,[M['河边芦苇'],M['蒲棒']],True)

# Drier earth grain on the ruin: a short run of shallow treads preserves the original flat summit.
# Unify the triangular material transitions along the existing flat top. Only the shader index changes.
rt=terrain.vertex_groups['寨址平顶']; rm=terrain.vertex_groups['寨址凸丘']; inside={v.index for v in terrain.data.vertices if any(g.group==rm.index for g in v.groups)}; summit={v.index for v in terrain.data.vertices if any(g.group==rt.index for g in v.groups)}
for f in terrain.data.polygons:
    if f.material_index in (2,3) and any(i not in summit for i in f.vertices): f.material_index=3
ruin=Mesh()
for i in range(15):
    x=109.7+i*.285; y=16.5+.16*sin(.35*i); z=height(x,y,land,None)
    if z is not None: ruin.box((x,y,z+.07),(.31,1.57+R.uniform(-.12,.11),.165),int(i%4==0),.014*sin(i))
ruin.out('寨址前坡 · 黄土残阶',road,[M['碎石'],bpy.data.materials['寨址 | 坡肩黄土']])

# Hand-made editable house-front details and both drying patches.
F=Mesh(); dm=[M[k] for k in ('旧工具木柄','竹器','竹器箍','石阶','晒铺谷粒','谷粒浅黄','新谷深黄','旧白布','靛蓝','金属')]
def basket(p,x,y,z,s=1):
    p.rings((x,y,z),[(0,.26*s),(.12*s,.34*s),(.42*s,.43*s),(.47*s,.42*s),(.45*s,.37*s),(.12*s,.29*s),(.02*s,.22*s)],1,14)
    p.rings((x,y,z),[(.43*s,.425*s),(.47*s,.435*s),(.49*s,.408*s),(.46*s,.38*s)],2,14)
    for j in range(12):
        a=2*pi*j/12; p.tube((x+.269*s*cos(a),y+.269*s*sin(a),z+.027*s),(x+.418*s*cos(a+.10),y+.418*s*sin(a+.10),z+.42*s),.014*s,.013*s,5,2)
for x,y,s in [(28.1,-29.75,.95),(28.2,-23.1,.77),(28.12,-22.2,.65),(23.35,-23.2,.9),(23.4,-22.0,.72),(25,-14.9,.69),(28.3,-17.8,.83)]: basket(F,x,y,height(x,y)+.08,s)
for i in range(7):
    y=-30.48+i*.19; x=28.85+R.uniform(-.18,.16); z=height(x,y)+.06; F.tube((x-.43,y,z),(x+.55,y+.13,z+R.uniform(1.0,1.89)),R.uniform(.029,.056),.026,6,0)
for xx,yy,w,h in [(24.9,-27.0,2.3,3.7),(24.9,-23.9,2.4,2.4),(26.75,-20.1,1.14,1.62)]:
    for i in range(1250 if h>2 else 430):
        x=xx+R.uniform(-w/2,w/2); y=yy+R.uniform(-h/2,h/2)
        k=((x-xx)/(w*.55))**6+((y-yy)/(h*.54))**6
        if k>1 or R.random()<.075+.24*k: continue
        z=height(x,y)+.102+(.075 if h==2.4 else .024)*(1-k)
        F.tube((x-.043,y,z),(x+.054,y+.015,z+R.uniform(-.01,.017)),R.uniform(.012,.029),.013,4,4+R.randrange(3))
    if h<2:
        for s in (-1,1):
            F.box((xx+s*w*.50,yy,height(xx,yy)+.13),(.067,h+.08,.14),0); F.box((xx,yy+s*h*.50,height(xx,yy)+.13),(w+.12,.065,.14),0)
# An inset-style doorway, facade rails, stone threshold and exposed rafter ends.
fr=Mesh(); src=[bpy.data.materials[k] for k in ('建筑 | 门窗内影','建筑 | 深色梁柱','建筑 | 门窗木料','民居 | 灰泥 1','院落 | 青石')]
fr.box((29.776,-24.67,4.61),(.188,1.0,2.18),0)
for k in range(5): fr.box((29.663,-25.02+.172*k,4.615),(.043,.15,2.02),1)
for y in (-25.22,-24.12): fr.box((29.59,y,4.64),(.22,.129,2.21),2)
fr.box((29.60,-24.67,5.73),(.21,1.23,.14),2); fr.box((29.70,-24.67,5.91),(.12,1.38,.18),0)
fr.box((29.11,-24.67,3.65),(.76,1.54,.19),4); fr.box((28.79,-24.67,3.54),(.58,1.67,.18),4)
fr.box((29.75,-24.66,4.19),(.17,12.20,.13),1); fr.box((29.74,-24.66,5.87),(.17,12.23,.13),1)
for y in (-30.60,-28.19,-25.85,-23.47,-21.09,-18.69):
    fr.box((29.66,y,4.91),(.19,.135,2.49),1); fr.box((29.65,y,3.76),(.22,.20,.26),4)
fr.out('11 号民居 · 临田木门、横梁与青石阶',detail,src)
# Overlapping semicircular tile profiles on the existing near roof, not a flat texture.
tiles=Mesh()
for j in range(49):
    y=-30.96+j*.26; yt=abs(y+24.64)/6.42; edge=.24*yt**7
    for k in range(16):
        a=k/16; b=(k+.95)/16; va=[]; rr=R.uniform(.054,.073)
        for t in (a,b):
            x=35.055-5.53*t; h=6.29+3.13*(1-t**.79)+edge*(.35+.65*t)+(.017 if t==a else .045)
            va.extend([(x,y+rr*cos(aa),h+rr*sin(aa)) for aa in (0,pi*.25,pi*.50,pi*.75,pi)])
        tiles.add(va,[(i,i+1,i+6,i+5) for i in range(4)],R.choices(range(6),[27,24,10,23,6,10])[0])
tiles.out('11 号民居 · 临田屋面的叠瓦纹理',detail,[bpy.data.materials[f'灰瓦 | {i}'] for i in range(1,7)],True)
for j in range(39):
    y=-30.92+j*.325; h=6.23+.20*(abs(y+24.64)/6.4)**6; F.box((29.69,y,h-.064),(.61,.085,.115),0)
F.tube((29.77,-19.2,5.53),(29.68,-21.65,5.37),.018,.018,6,2); F.tube((29.68,-21.65,5.37),(29.76,-22.42,5.52),.018,.016,6,2)
for j,(yy,w,h,m) in enumerate([(-20.056,.73,.60,7),(-21.0,.56,.52,7),(-21.78,.54,.38,8)]):
    n=len(F.v); v=[]
    for a in range(8):
        t=a/7; y=yy+(t-.5)*w; z=5.43+.12*abs(y+21.25)/2
        for b in range(2): v.append((29.63+.033*cos(a*2.3)+.056*b,y+.046*b,z-h*b*(.93+.09*sin(a))))
    F.add(v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(7)],m)
F.out('晒谷场 · 谷粒、箩筐、农具与衣物',detail,dm)
P=Mesh()
for x,y,h,s in [(25.3,-9.65,3.8,1),(25.5,-11.16,4.25,.9),(26.3,-10.36,4.75,1),(24.9,-10.42,3.68,.93)]:
    z=height(x,y)
    for j in range(5):
        a=R.random()*6.28; xx=x+R.uniform(-.44,.44); yy=y+R.uniform(-.44,.44); hh=h*R.uniform(.76,1.07); dx=R.uniform(-.27,.26); dy=R.uniform(-.31,.31)
        P.tube((xx,yy,z),(xx+dx,yy+dy,z+hh),.043*s,.015,6,0)
        for k in range(7):
            a+=2.399; q=.46+.075*k; qx=xx+dx*q; qy=yy+dy*q; qz=z+hh*q; d=R.uniform(.33,.68); u=qx+cos(a)*d; v=qy+sin(a)*d
            P.tube((qx,qy,qz),(u,v,qz+.19),.013,.006,5,0)
            for t in range(5):
                a+=2.03; blade(P,qx+(u-qx)*t*.215,qy+(v-qy)*t*.215,qz+.09*t,.19,.024,a,.18+R.random()*.12,1+R.randrange(3))
P.out('晒坝竹数丛 · 枝叶与节秆',plant,[bpy.data.materials['竹子 | 竹秆'],*leafm[:3]])

# Figures are restrained, with poses and costume colors chosen from their role in the film.
figure_m=[M[k] for k in ('肤色','乌发','草帽','靛蓝','石青','土红','藕粉','布黄','灰裤','旧白布','鞋','旧工具木柄','竹器','金属')]

def person(name,x,y,ang,scale,shirt,mode,hat=True,phase=0):
    p=Mesh(); z=(bank_grade(x,y)+.032 if name.startswith(('村道嬉跑','拖拉机驾驶员')) else height(x,y)+(.10 if x>21 and y<-16 else .025)); ca,sa=cos(ang),sin(ang)
    def v(a): u,t,h=a; return Vector((x+scale*(u*ca-t*sa),y+scale*(u*sa+t*ca),z+scale*h))
    def seg(a,b,r,rt,m,n=7): p.tube(v(a),v(b),r*scale,rt*scale,n,m)
    def ball(a,d,m,rx=0): p.oval(v(a),[scale*k for k in d],m,Quaternion((0,0,1),ang)@Quaternion((1,0,0),rx),9)
    working=mode in ('bend','sweep'); walk=mode=='walk'; hip=(0,0,.91); shoulder=(0,.44 if mode=='bend' else .28 if working else .015,1.22 if mode=='bend' else 1.33 if working else 1.40); neck=(0,shoulder[1]+.025,shoulder[2]+.065)
    seg(hip,shoulder,.197,.222,shirt,10); ball((0,0,.89),(.195,.138,.12),8); ball(shoulder,(.222,.133,.096),shirt)
    ball(neck,(.064,.066,.093),0); head=(0,neck[1]+.016,neck[2]+.127)
    ball(head,(.105,.098,.126),0); ball((0,head[1]-.017,head[2]+.062),(.112,.106,.092),1); ball((0,head[1]+.10,head[2]-.005),(.030,.029,.028),0)
    if hat:
        ball((0,head[1]-.010,head[2]+.10),(.226,.224,.028),2,-.13 if working else .04); ball((0,head[1]-.008,head[2]+.143),(.143,.141,.062),2)
    for s in (-1,1):
        f=s*(1 if phase%2 else -1); foot=(.115*s,(.30*f if walk else -.09+(s+1)*.067),(.04 if f<0 and walk else 0)+.045); knee=(.105*s,.15*f if walk else .10,.49)
        seg((.101*s,0,.92),knee,.101,.079,8); seg(knee,foot,.078,.061,8); ball((foot[0],foot[1]+.069,foot[2]),(.077,.137,.052),10)
        a=(s*.18,shoulder[1],shoulder[2]);
        if working:
            b=(s*.23,shoulder[1]+.20,shoulder[2]-.22); c=(s*.13,shoulder[1]+.37,shoulder[2]-.32-.084*s)
        elif walk:
            b=(s*.26,.15*f,1.16+.10*f); c=(s*.23,.30*f,1.08+.23*f)
        elif mode=='carry':
            b=(s*.32,.14,1.19); c=(s*.45,.05,1.43)
        else:
            b=(s*.23,.04,1.15); c=(s*.19,.08,.94)
        seg(a,b,.078,.062,shirt); seg(b,c,.061,.045,shirt if shirt==3 or walk else 0); ball(c,(.053,.046,.054),0)
    if mode=='sweep':
        a=(.13,.64,1.13); b=(-.27,1.27,.17); seg(a,b,.026,.020,11); seg((-.54,1.24,.145),(.02,1.25,.156),.035,.034,11)
        for i in range(6):
            u=-.54+.109*i; seg((u,1.25,.16),(u+.038,1.42,.072),.012,.011,11)
    if mode=='carry':
        seg((-.89,.012,1.51),(.89,.012,1.48),.025,.026,11)
        for k in (-1,1):
            a=v((k*.74,.013,1.50)); b=v((k*.74,.02,.40)); p.tube(a,b,.019*scale,.015*scale,5,11)
            p.rings(b,[(0,.16*scale),(.05*scale,.20*scale),(.32*scale,.24*scale),(.35*scale,.23*scale),(.33*scale,.19*scale),(.06*scale,.155*scale)],12,10)
    obj=p.out(name,detail,figure_m,True); offset=Vector((x,y,z));
    for vert in obj.data.vertices: vert.co-=offset
    obj.location=offset; return obj

for i,(x,y,a,shirt,mo) in enumerate([(25.8,-22.8,1.47,3,'sweep'),(25.2,-25.46,-1.45,5,'sweep'),(-19.2,-23.5,.23,3,'bend'),(-21.2,-24.1,-2.3,5,'bend'),(-9.6,-20.0,-2.5,7,'bend'),(-15.8,-7.6,-.9,5,'bend'),(-17.1,-4.86,-1.4,3,'carry'),(-25.9,1.4,1.4,4,'bend'),(-27.0,4.2,-1.7,7,'bend'),(8.95,4.5,2.8,4,'walk')]):
    person(('晒坝晒谷 · ' if i<2 else '水田劳作 · ')+str(i+1),x,y,a,1.05 if i<2 else 1.0,shirt,mo,i>1,i)
for i,(x,off,shirt) in enumerate([(-12.3,-.47,3),(-10.1,.38,5),(-8.7,-.37,7),(-7.0,.33,6)]):
    child=person('村道嬉跑 · '+str(i+1),x,bank_y(x)+off,1.48,.82+.04*i,shirt,'walk',False,i)
    child.keyframe_insert('location',frame=1); child.location+=Vector((-3.1,-.06,-.06)); child.keyframe_insert('location',frame=121)

def chicken(x,y,a,s):
    p=Mesh(); z=height(x,y)+.10; f=Vector((cos(a),sin(a),0)); side=Vector((-sin(a),cos(a),0)); v=Vector((x,y,z));
    def point(u,w,h): return v+s*(u*f+w*side+Vector((0,0,h)))
    q=Quaternion((0,0,1),a)
    p.oval(point(0,0,.25),(.22*s,.114*s,.147*s),0,q); p.oval(point(.16,0,.39),(.086*s,.077*s,.126*s),0,q); p.oval(point(.206,0,.48),(.076*s,.068*s,.068*s),0,q)
    p.tube(point(.251,0,.48),point(.35,0,.47),.028*s,.003,6,2); p.oval(point(.206,0,.544),(.057*s,.025*s,.033*s),2,q)
    for delta in (-.054,0,.054): p.tube(point(-.12,delta,.28),point(-.31,delta*1.27,.48),.043*s,.012,6,1)
    for delta in (-.06,.06): p.tube(point(.02,delta,.17),point(.02,delta,.012),.014*s,.012*s,6,2); p.tube(point(.02,delta,.015),point(.10,delta,.016),.012*s,.006,5,2)
    p.out('晒坝鸡 · '+str(round(x,1)),detail,[M['鸡羽'],M['深羽'],M['新谷深黄']],True)
for x,y,a,s in [(24.8,-28.45,.8,1),(26.7,-16.7,2.6,.96),(26.4,-15.6,-1.1,.68)]: chicken(x,y,a,s)
dg=Mesh(); x,y=26.3,-28.77; z=height(x,y)+.105; a=-2.05; q=Quaternion((0,0,1),a)
def dog(u,v,h): return Vector((x,y,z))+q@Vector((u,v,h))
dg.oval(dog(0,0,.37),(.31,.125,.135),0,q); dg.oval(dog(.239,0,.47),(.136,.101,.15),0,q); dg.oval(dog(.32,0,.55),(.126,.098,.104),0,q); dg.oval(dog(.41,0,.512),(.084,.063,.056),0,q); dg.oval(dog(.48,0,.525),(.023,.047,.026),1,q)
for s in (-1,1):
    dg.tube(dog(.318,s*.067,.58),dog(.288,s*.078,.704),.046,.008,6,1); dg.oval(dog(.383,s*.081,.563),(.016,.011,.015),1,q)
    for t in (-1,1):
        dg.tube(dog(.19*t,s*.085,.328),dog(.17*t-s*.05,s*.087,.14),.060,.037,7,0); dg.tube(dog(.17*t-s*.05,s*.087,.14),dog(.18*t-s*.07,s*.087,.034),.038,.028,7,0); dg.oval(dog(.18*t-s*.07+.029,s*.087,.027),(.063,.036,.033),1,q)
dg.tube(dog(-.27,0,.397),dog(-.44,.019,.59),.056,.040,7,0); dg.tube(dog(-.44,.019,.59),dog(-.365,.032,.68),.040,.013,7,1); dg.out('晒坝 · 小黄狗',detail,[M['竹器'],M['深羽']],True)

# Tractor with treaded wheels and bamboo baskets. Dimensions are illustrative, not a vehicle asset copy.
T=Mesh(); tm=[M[k] for k in ('锈红铁','轮胎','金属','旧工具木柄','竹器','竹器箍')]; tx=3.6; ty=bank_y(tx)-.09; tz=bank_grade(tx,ty)+.02; ang=.02

def tractor_coord(x,y,z): return (tx+x*cos(ang)-y*sin(ang),ty+x*sin(ang)+y*cos(ang),tz+z)
for x,y,z,w,d,h,m in [(-.90,0,.66,1.6,.83,.39,0),(-1.13,0,.92,1.22,.63,.48,0),(-1.84,0,.85,.15,.69,.44,2),(-.44,0,.59,1.97,.76,.23,2),(.13,0,.98,.38,.47,.13,1),(1.79,0,.68,2.16,1.4,.18,3),(1.79,.68,1.04,2.2,.07,.58,3),(1.79,-.68,1.04,2.2,.07,.58,3),(2.89,0,1.04,.07,1.41,.58,3)]: T.box(tractor_coord(x,y,z),(w,d,h),m,ang)
for x,rad,span in [(-1.55,.37,.55),(.07,.57,.62),(2.08,.45,.68)]:
    for s in (-1,1):
        y=span*s; T.tube(tractor_coord(x,y-.13,rad),tractor_coord(x,y+.13,rad),rad,rad,16,1); T.tube(tractor_coord(x,y-.148,rad),tractor_coord(x,y+.148,rad),rad*.62,rad*.62,12,2)
        for j in range(17):
            a=2*pi*j/17; c=Vector(tractor_coord(x+cos(a)*rad,y,rad+sin(a)*rad)); T.tube(c-Vector((-.022,.15,.015)),c+Vector((-.022,.15,.015)),.049,.046,5,1)
T.tube(tractor_coord(-.83,.23,1.07),tractor_coord(-.83,.23,1.64),.040,.036,7,2)
for x,y in [(1.27,-.27),(1.39,.30),(2.14,-.32),(2.16,.29),(2.65,-.05)]:
    xx,yy,zz=tractor_coord(x,y,.80); T.rings((xx,yy,zz),[(0,.21),(.1,.27),(.51,.32),(.55,.31),(.52,.27),(.04,.18)],4); T.rings((xx,yy,zz),[(.33,.303),(.36,.314),(.39,.306),(.39,.28)],5)
tractor=T.out('村道小拖拉机 · 竹筐拖斗',detail,tm,True)
p=Mesh(); p.tube(tractor_coord(-.46,0,.9),tractor_coord(-.43,0,1.39),.043,.036,7,2); p.rings(tractor_coord(-.45,0,1.38),[(0,.17),(.033,.17),(.035,.14),(0,.14)],2,14); p.out('小拖拉机 · 方向盘',detail,tm,True)
driver=person('拖拉机驾驶员',tx+.14,ty,pi*.5,.66,4,'walk',True); driver.scale.z=.75; driver.location.z+=.89
for actor in (tractor,driver,scene.objects['小拖拉机 · 方向盘']):
    actor.keyframe_insert('location',frame=1); actor.location.x-=2.9; actor.location.y+=.10; actor.keyframe_insert('location',frame=121)

# A world-space sky has real parallax from the landscape, not an overlaid video frame.
w=scene.world; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; n.clear()
def node(t,pos):
    o=n.new(t); o.location=pos; return o

def ramp(parent,stops,pos):
    a=node('ShaderNodeValToRGB',pos); r=a.color_ramp
    r.elements[0].position=stops[0][0]; r.elements[-1].position=stops[-1][0]
    for i,(p,c) in enumerate(stops):
        e=r.elements[0] if not i else r.elements[-1] if i==len(stops)-1 else r.elements.new(p); e.color=color(c) if isinstance(c,str) else (c,c,c,1)
    l.new(parent,a.inputs[0]); return a.outputs[0]

tex=node('ShaderNodeTexCoord',(-1150,80)); sep=node('ShaderNodeSeparateXYZ',(-930,345)); l.new(tex.outputs['Normal'],sep.inputs[0]); neg=node('ShaderNodeMath',(-752,345)); neg.operation='MULTIPLY'; neg.inputs[1].default_value=-1; l.new(sep.outputs['Z'],neg.inputs[0]);
sky=ramp(neg.outputs[0],[(0,'eee8d1'),(.13,'ccdfdf'),(.32,'9fc5d5'),(.61,'81acc9'),(1,'709dc4')],(-505,345))
a=node('ShaderNodeVectorMath',(-940,12)); a.operation='MULTIPLY'; a.inputs[1].default_value=(2.3,2.5,5.7); l.new(tex.outputs['Normal'],a.inputs[0]); cloud=node('ShaderNodeTexNoise',(-740,30)); cloud.inputs['Scale'].default_value=3.1; cloud.inputs['Detail'].default_value=3.1; cloud.inputs['Roughness'].default_value=.67; l.new(a.outputs[0],cloud.inputs[0]);
mask=ramp(cloud.outputs['Fac'],[(.22,.006),(.45,.055),(.54,.30),(.605,.73),(.71,.97)],(-505,55));
mix=node('ShaderNodeMixRGB',(-53,320)); l.new(mask,mix.inputs[0]); l.new(sky,mix.inputs[1]); mix.inputs[2].default_value=color('faf3df');
visible=node('ShaderNodeBackground',(175,320)); l.new(mix.outputs[0],visible.inputs['Color']); visible.inputs['Strength'].default_value=.94
ambient=node('ShaderNodeBackground',(175,70)); ambient.inputs['Color'].default_value=(.71,.82,1,1); ambient.inputs['Strength'].default_value=.48
lp=node('ShaderNodeLightPath',(165,545)); mx=node('ShaderNodeMixShader',(400,270)); l.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); l.new(ambient.outputs[0],mx.inputs[1]); l.new(visible.outputs[0],mx.inputs[2]); out=node('ShaderNodeOutputWorld',(620,275)); l.new(mx.outputs[0],out.inputs['Surface'])
for o in scene.objects:
    if o.type=='LIGHT': o.hide_render=True
sd=bpy.data.lights.new('插画斜阳 · 柔边','SUN'); sd.energy=2.0; sd.angle=.20; sd.color=(1.0,.924,.815); sun=bpy.data.objects.new(sd.name,sd); rig.objects.link(sun); sun.rotation_euler=Vector((.61,-.52,-.72)).to_track_quat('-Z','Y').to_euler()

camera_data=bpy.data.cameras.new('环游参考 · 田野推向晒坝'); camera_data.type='PERSP'; camera_data.lens=36; camera_data.clip_start=.12; camera_data.clip_end=1100; camera_data.passepartout_alpha=1
cam=bpy.data.objects.new(camera_data.name,camera_data); rig.objects.link(cam); cam.rotation_mode='QUATERNION'; last=None
for frame,place,target,lens in [(1,(-38,-47.0,25.6),(47,12,7.9),34.6),(30,(-34,-45.7,24.0),(45,10.1,8.0),35.6),(61,(-25.5,-42.0,21.8),(41,4.8,8.3),37.0),(90,(-10.5,-38.9,17.8),(37,-4.2,9.6),38.5),(121,(.4,-35.9,14.6),(35,-13.0,10.12),38.4)]:
    q=(Vector(target)-Vector(place)).to_track_quat('-Z','Y');
    if last and q.dot(last)<0: q.negate()
    last=q.copy(); cam.location=place; cam.rotation_quaternion=q; camera_data.lens=lens
    cam.keyframe_insert('location',frame=frame); cam.keyframe_insert('rotation_quaternion',frame=frame); camera_data.keyframe_insert('lens',frame=frame)
cam['参考']='环游视频.mp4；约 5 秒，从田野、水渠和村道推进到 11 号民居临田晒坝。'
scene.camera=cam; scene.frame_start=1; scene.frame_end=121; scene.render.fps=24; scene.render.fps_base=1; scene.frame_set(1)
for frame,title in [(1,'参考 0:00 · 田坝、水渠与村落'),(61,'参考 0:02.5 · 越过田埂'),(121,'参考 0:05 · 老宅前晒坝')]: scene.timeline_markers.new(title,frame=frame)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            s=area.spaces.active; s.clip_end=1100; s.region_3d.view_perspective='CAMERA'; s.region_3d.view_camera_zoom=0; s.overlay.show_overlays=False
            s.shading.color_type='MATERIAL'
scene['视频还原']='基于环游视频开场、过渡、结尾观察。未把参考帧当背景，新增内容均是真实可编辑的三维场景。'
scene['视频还原 · 布局']='原 16 处建筑、田坝、塘沟、道路和寨址网格原地保留；通过周边山体、田间植被、道具和透视镜头还原氛围。人像、衣物和车辆为简化几何；不是逐像素复刻。'
scene.render.engine='CYCLES'; scene.cycles.samples=24; scene.cycles.use_denoising=True; scene.cycles.adaptive_threshold=.035; scene.cycles.max_bounces=4; scene.cycles.diffuse_bounces=2; scene.cycles.glossy_bounces=2
scene.render.resolution_x=960; scene.render.resolution_y=960; scene.render.resolution_percentage=100; scene.render.film_transparent=False
scene.view_settings.view_transform='AgX'; scene.view_settings.look='AgX - Medium High Contrast'; scene.view_settings.exposure=.04
# Fine restrained paper grain in compositing; it does not replace scene geometry or textures.
nt=bpy.data.node_groups.new('插画成像 · 细颗粒纸面','CompositorNodeTree'); scene.compositing_node_group=nt
nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor'); ni=nt.nodes; li=nt.links
render=ni.new('CompositorNodeRLayers'); render.location=(-460,90); output=ni.new('NodeGroupOutput'); output.location=(300,80)
try:
    im=bpy.data.images.new('程序生成 · 插画纸纹',width=960,height=960,alpha=False,float_buffer=False)
    import numpy as np
    rg=np.random.default_rng(107); f=rg.random((960,960),dtype=np.float32); dep=(f+np.roll(f,1,axis=0)*.35+np.roll(f,1,axis=1)*.28)/1.63; dep=.38+dep*.24
    px=np.empty((960,960,4),dtype=np.float32); px[:,:,:3]=dep[:,:,None]; px[:,:,3]=1; im.colorspace_settings.name='Non-Color'; im.pixels.foreach_set(px.ravel()); im.pack()
    t=ni.new('CompositorNodeImage'); t.image=im; t.location=(-460,-120); sc=ni.new('CompositorNodeScale'); sc.inputs['Type'].default_value='Render Size'; sc.location=(-230,-120); li.new(t.outputs['Image'],sc.inputs['Image']); mx=ni.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='SOFT_LIGHT'; mx.inputs[0].default_value=.23; mx.location=(42,65); li.new(render.outputs['Image'],mx.inputs[6]); li.new(sc.outputs['Image'],mx.inputs[7]); li.new(mx.outputs[2],output.inputs['Image'])
except Exception as e:
    print('PAPER_GRAIN_FALLBACK',e); li.new(render.outputs['Image'],output.inputs['Image'])
scene.render.image_settings.file_format='PNG'; scene.render.filepath='//环游还原帧_'
bpy.context.preferences.filepaths.save_version=0
if '--draft' not in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE/'故乡小村_环游还原版.blend'))
if '--draft' in sys.argv:
    scene.render.resolution_percentage=57; scene.cycles.samples=13; scene.render.image_settings.file_format='PNG'
    try:
        p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.refresh_devices()
        for d in p.devices: d.use=d.type=='OPTIX'
        scene.cycles.device='GPU'
    except Exception as e: print(e)
    for f in (1,121):
        scene.frame_set(f); scene.render.filepath=str(WORK/f'orbit_draft_{f:03d}.png'); bpy.ops.render.render(write_still=True)

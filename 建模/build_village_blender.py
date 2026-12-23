# -*- coding: utf-8 -*-
"""Build an editable Blender scene from the final SVG plan, not the draft JSON."""
import bpy
import math
import random
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from math import sin, cos, pi, hypot, exp, sqrt
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree

# Revised SVG keeps the e292 caption but omits the north/south road stroke.
# Restore the original route beside (not over) the relocated irrigation ditch.
MIDDLE_ROAD_PLAN = ((2052,1408),(2057,1530),(2056,1652),(2058,1915),(2059,2227),(2050,2261))
RUIN_FOOTPRINT_SCALE = 1.30
RUIN_RELIEF_SCALE = .60
RUIN_RISE = 7.5 * RUIN_RELIEF_SCALE


def add_middle_road(scene):
    import bpy
    import math
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    coll=next(c for c in scene.collection.children if c.name.startswith('03 ·'))
    name='穿过田野的泥土路 · 南北向'
    existing=coll.objects.get(name)
    if existing is not None: return existing
    ground=[o for o in scene.objects if o.type=='MESH' and (o.name.startswith(('连续地形','一级旱地 ·','二级稻田 ·','三级稻田 ·','四级稻田 ·','灌溉沟 ·','绕山泥土公路','田间横路及北段','一级旱地南沿小路')))]
    assert any(o.name.startswith('连续地形') for o in ground)
    vs=[]; fs=[]
    for o in ground:
        k=len(vs); vs.extend(o.matrix_world@v.co for v in o.data.vertices)
        fs.extend(tuple(k+i for i in f.vertices) for f in o.data.polygons)
    surface=BVHTree.FromPolygons(vs,fs,epsilon=.00001)
    scale=.112
    points=[Vector(((x-1974)*scale,(1995-y)*scale)) for x,y in MIDDLE_ROAD_PLAN]
    centers=[]
    for a,b in zip(points,points[1:]):
        n=math.ceil((b-a).length/.34)
        centers.extend(a.lerp(b,j/n) for j in range(n))
    centers.append(points[-1]); seq=[]
    for i,c in enumerate(centers):
        d=(centers[min(i+1,len(centers)-1)]-centers[max(i-1,0)]).normalized(); side=Vector((-d.y,d.x)); heights=[]
        for x in (-1.36,-.95,-.48,0,.48,.95,1.36):
            pos=c+x*side; hit,*_=surface.ray_cast((pos.x,pos.y,55),(0,0,-1),90)
            if hit is not None: heights.append(hit.z)
        assert heights, (i,c)
        seq.append((c,side,max(heights)))
    out=[]; faces=[]; mats=[]
    offsets=(-1.36,-1.15,-.65,-.52,0,.52,.65,1.15,1.36)
    for i,(c,side,h) in enumerate(seq):
        # A short feather keeps the road continuous across raised field lips.
        h=max(seq[j][2]-.25*abs(i-j) for j in range(max(0,i-4),min(len(seq),i+5)))
        for x in offsets:
            pos=c+x*side; out.append((pos.x,pos.y,h+.145+.033*(1-(x/1.36)**2)))
    n=len(offsets)
    for i in range(len(seq)-1):
        for j in range(n-1):
            k=n*i+j; faces.append((k,k+n,k+n+1,k+1)); mats.append(1 if j in (0,n-2) else 2 if j in (2,5) else 0)
    for j in (0,n-1):
        lower=len(out)
        for i in range(len(seq)):
            x,y,z=out[i*n+j]; hit,*_=surface.ray_cast((x,y,55),(0,0,-1),90)
            out.append((x,y,min(z-.06,hit.z-.075) if hit is not None else z-.12))
        for i in range(len(seq)-1):
            a,b=i*n+j,(i+1)*n+j; face=(a,lower+i,lower+i+1,b)
            faces.append(face if j==0 else face[::-1]); mats.append(1)
    org=Vector(out[len(seq)//2*n+n//2]); data=bpy.data.meshes.new(name)
    data.from_pydata([Vector(v)-org for v in out],[],faces); data.update()
    for m in ('道路 | 夯土','道路 | 草土路肩','道路 | 浅车辙'): data.materials.append(bpy.data.materials[m])
    for face,idx in zip(data.polygons,mats): face.material_index=idx; face.use_smooth=True
    ob=bpy.data.objects.new(name,data); coll.objects.link(ob); ob.location=org
    ob['SVG 图元']='e292（新版文字标注；按上一版道路及截图补线）'
    ob['尺寸说明']='路面与路肩总宽 2.72 m（示意），沿灌溉沟东侧连接北侧田边与南侧公路。'
    return ob


def apply_sky_and_ochre(scene):
    import bpy

    def rgba(s):
        rgb=[int(s[i:i+2],16)/255 for i in (0,2,4)]
        return tuple(((x+.055)/1.055)**2.4 if x>.04045 else x/12.92 for x in rgb)+(1,)

    def earth(name,a,b):
        m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.diffuse_color=rgba(a); m.use_nodes=True
        nt=m.node_tree; nt.nodes.clear()
        out=nt.nodes.new('ShaderNodeOutputMaterial'); bs=nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Roughness'].default_value=.89
        g=nt.nodes.new('ShaderNodeNewGeometry'); t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=1.17; t.inputs['Detail'].default_value=3.7
        nt.links.new(g.outputs['Position'],t.inputs['Vector'])
        r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.16; r.color_ramp.elements[0].color=rgba(a); r.color_ramp.elements[1].position=.88; r.color_ramp.elements[1].color=rgba(b)
        nt.links.new(t.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs['Color'],bs.inputs['Base Color'])
        n=nt.nodes.new('ShaderNodeBump'); n.inputs['Strength'].default_value=.21; n.inputs['Distance'].default_value=.095
        nt.links.new(t.outputs['Fac'],n.inputs['Height']); nt.links.new(n.outputs['Normal'],bs.inputs['Normal']); nt.links.new(bs.outputs['BSDF'],out.inputs['Surface'])
        return m

    ground=scene.objects.get('连续地形 · 后山与塘口'); assert ground and ground.type=='MESH'
    mound=ground.vertex_groups.get('寨址凸丘'); top=ground.vertex_groups.get('寨址平顶'); assert mound and top
    group_sets=[{v.index for v in ground.data.vertices if any(g.group==vg.index and g.weight>.5 for g in v.groups)} for vg in (mound,top)]
    top_mat=earth('寨址 | 平顶黄土','c39758','e1bd7a')
    slope_mat=earth('寨址 | 坡肩黄土','a5763d','c5995a')
    mats=ground.data.materials
    for m in (top_mat,slope_mat):
        if mats.find(m.name)<0: mats.append(m)
    slots=[mats.find(m.name) for m in (slope_mat,top_mat)]; counts=[0,0]
    hill=ground.vertex_groups.get('后山地表')
    hill_verts={v.index for v in ground.data.vertices if any(g.group==hill.index for g in v.groups)} if hill else set()
    for f in ground.data.polygons:
        if sum(i in group_sets[0] for i in f.vertices)<=len(f.vertices)//2:
            if f.material_index in slots: f.material_index=int(sum(i in hill_verts for i in f.vertices)>len(f.vertices)//2)
            continue
        j=int(sum(i in group_sets[1] for i in f.vertices)>len(f.vertices)//2)
        f.material_index=slots[j]; counts[j]+=1
    assert all(counts), counts
    ground.data.update()

    w=scene.world or bpy.data.worlds.new('柔光环境'); scene.world=w; w.use_nodes=True
    nt=w.node_tree; N=nt.nodes; L=nt.links
    output=next((n for n in N if n.type=='OUTPUT_WORLD' and n.is_active_output),None)
    if output is None: output=N.new('ShaderNodeOutputWorld')
    sky_mix=N.get('村庄 · 仅相机见到天空')
    if sky_mix is None:
        surface=output.inputs['Surface']
        previous=surface.links[0].from_socket if surface.is_linked else None
        if previous is None:
            ambient=N.new('ShaderNodeBackground'); ambient.inputs[0].default_value=(.41,.46,.55,1); ambient.inputs[1].default_value=.48; previous=ambient.outputs['Background']
        sky_mix=N.new('ShaderNodeMixShader'); sky_mix.name='村庄 · 仅相机见到天空'; sky_mix.location=(580,160)
        L.new(previous,sky_mix.inputs[1]); rays=N.new('ShaderNodeLightPath'); rays.location=(330,410); L.new(rays.outputs['Is Camera Ray'],sky_mix.inputs[0]); L.new(sky_mix.outputs[0],surface)
        direction=N.new('ShaderNodeTexCoord'); direction.location=(-800,140)
        # Window coordinates vary across an orthographic image; world ray direction does not.
        sep=N.new('ShaderNodeSeparateXYZ'); sep.location=(-570,200); L.new(direction.outputs['Window'],sep.inputs[0])
        horizon=N.new('ShaderNodeValToRGB'); horizon.location=(-140,250); horizon.color_ramp.elements[0].color=rgba('d3e9f5'); horizon.color_ramp.elements[1].color=rgba('81b0d8'); L.new(sep.outputs['Y'],horizon.inputs['Fac'])
        cloudscale=N.new('ShaderNodeVectorMath'); cloudscale.operation='MULTIPLY'; cloudscale.location=(-570,-115); cloudscale.inputs[1].default_value=(1.20,2.75,1.0); L.new(direction.outputs['Window'],cloudscale.inputs[0])
        noise=N.new('ShaderNodeTexNoise'); noise.location=(-390,-105); noise.inputs['Scale'].default_value=3.5; noise.inputs['Detail'].default_value=3.0; L.new(cloudscale.outputs['Vector'],noise.inputs['Vector'])
        cloud=N.new('ShaderNodeValToRGB'); cloud.location=(-140,-85); cloud.color_ramp.elements[0].position=.50; cloud.color_ramp.elements[1].position=.72; cloud.color_ramp.elements[1].color=(.60,.60,.60,1); L.new(noise.outputs['Fac'],cloud.inputs['Fac'])
        mix=N.new('ShaderNodeMixRGB'); mix.location=(125,130); mix.inputs[2].default_value=rgba('f4f8fc'); L.new(cloud.outputs['Color'],mix.inputs[0]); L.new(horizon.outputs['Color'],mix.inputs[1]); backdrop=N.new('ShaderNodeBackground'); backdrop.location=(350,135); backdrop.inputs['Strength'].default_value=1.18; L.new(mix.outputs[0],backdrop.inputs['Color']); L.new(backdrop.outputs['Background'],sky_mix.inputs[2])
    # The oversized studio floor would hide the world in all three existing views.
    # Keep its data available, but let the camera see the sky itself.
    for o in scene.objects:
        if o.name.startswith('影棚底色') and o.type=='MESH': o.hide_render=True; o.hide_set(True)
    scene.render.film_transparent=False
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D': continue
            s=area.spaces.active.shading
            s.background_type='VIEWPORT'; s.background_color=rgba('a9cde7')[:3]; area.tag_redraw()
    return {'mound_faces':counts[0],'plateau_faces':counts[1],'world':w.name}


BASE = Path(__file__).resolve().parent
SVG = BASE / '村庄平面图 .svg'
PNG = BASE / '村庄平面图.png'
OUT = BASE / '故乡小村_新版.blend'
OVERVIEW = '故乡小村_新版_全景.png'
DETAIL = '故乡小村_新版_老宅近景.png'
TOP = '故乡小村_新版_俯视.png'
R = random.Random(230626)
S = .112
OX, OY = 1974, 1995
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = '故乡小村 | Village Diorama'
scene.unit_settings.system = 'METRIC'
scene['建模底图'] = SVG.name
scene['尺度说明'] = '平面图为非测绘示意。约定 1 SVG 单位 = 0.112 Blender 米；高程、层高、材质及建筑立面均为推定。'
scene['操作'] = '布局集合按类别分组；建筑部件从属各自根节点。相机：全村鸟瞰、老宅近景、正俯视。参考底图为隐藏集合。'
scene['方向说明'] = '保留图面上下左右关系，未推定地理方位。'
scene['田坝分级'] = '一级（村基、旱地）最高，二至四级稻田逐级下降；田面示意标高 +3.55 / +2.33 / +1.61 / +0.69 m。'
scene['寨址'] = f'按 u1051、u1053、u1054 等高线塑造黄土平顶；平面轮廓系数 {RUIN_FOOTPRINT_SCALE:g}，相对隆起 {RUIN_RISE:g} 米（示意）。'
bpy.context.preferences.filepaths.save_version = 0


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c


land = collection('01 · 地台与后山')
fields = collection('02 · 稻田、菜地与田埂')
roads = collection('03 · 土路、山径与院坝')
water = collection('04 · 池塘、堰塘与灌溉水系')
buildings = collection('05 · 村落建筑')
old = collection('老宅 · 堂屋、祠堂、厢房、门厅', buildings)
homes = collection('民居与附屋', buildings)
plants = collection('06 · 林木、竹丛与桉树')
details = collection('07 · 水井与院落细节')
shots = collection('08 · 相机与灯光')
ref = collection('09 · 原平面图（对照时显示）')


def linear(c):
    return ((c + .055) / 1.055) ** 2.4 if c > .04045 else c / 12.92


def color(h):
    h=h.strip('#'); return tuple(linear(int(h[i:i+2], 16)/255) for i in (0,2,4))+(1,)


def mat(name, a, b=None, scale=1, rough=.75, bump=0, metal=0):
    m=bpy.data.materials.new(name); m.diffuse_color=color(a); m.use_nodes=True
    nt=m.node_tree; bs=nt.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=color(a)
    bs.inputs['Roughness'].default_value=rough; bs.inputs['Metallic'].default_value=metal
    if b or bump:
        geo=nt.nodes.new('ShaderNodeNewGeometry'); tex=nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value=scale; tex.inputs['Detail'].default_value=3.1
        tex.inputs['Roughness'].default_value=.68; nt.links.new(geo.outputs['Position'],tex.inputs['Vector'])
        if b:
            ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=.18; ramp.color_ramp.elements[0].color=color(a)
            ramp.color_ramp.elements[1].position=.84; ramp.color_ramp.elements[1].color=color(b)
            nt.links.new(tex.outputs['Fac'],ramp.inputs[0]); nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
        if bump:
            n=nt.nodes.new('ShaderNodeBump'); n.inputs['Strength'].default_value=.24; n.inputs['Distance'].default_value=bump
            nt.links.new(tex.outputs['Fac'],n.inputs['Height']); nt.links.new(n.outputs[0],bs.inputs['Normal'])
    return m


grass=mat('地表 | 浅苔与野草','647c42','a5ac6b',.36,bump=.15)
hill_grass=mat('后山 | 林下草土','556d3d','8a9b57',.26,bump=.24)
earth=mat('地台 | 沙褐色土层','76614a','a18a6c',.76,bump=.16)
earth_low=mat('地台 | 深层泥土','534637','7b644e',.68,bump=.1)
studio=mat('背景 | 暖灰纸','d0c4ad')
roadmat=mat('道路 | 夯土','a1835a','d1b381',1.1,bump=.11)
roadside=mat('道路 | 草土路肩','89754d','b7996e',1.6,bump=.10)
trackmat=mat('道路 | 浅车辙','b39364','c3a479',2.4,bump=.04)
yardmat=mat('院坝 | 细砂与夯土','b0a47f','d2c39f',2,bump=.075)
terrace=mat('田坎 | 泥土切面','6d6042','9c8158',1.38,bump=.15)
ridge=mat('田埂 | 草脊','7f8245','a4a567',1.55,bump=.08)
field_m=[]
for idx,(a,b) in enumerate([('7e914e','b0b971'),('70854c','a6b86c'),('8e9c58','bdc481'),('829359','aebb80'),('77864b','a1ad65'),('889257','b3b879')]):
    field_m.append(mat(f'稻田 | 色阶 {idx+1}',a,b,.67,bump=.12))
cropm=[mat('稻苗 | 青绿','748e40'),mat('稻苗 | 浅绿','a6b05d'),mat('稻苗 | 深绿','657c3e')]
vegsoil=mat('菜畦 | 湿润土壤','786849','9f8b5e',1.6,bump=.09)
slope_soil=mat('坡耕地 | 干土','a87d39','d7ac59',1.3,bump=.1)
slope_crop=[mat('坡地作物 | 谷金 '+str(i+1),a,b,3.2,bump=.11) for i,(a,b) in enumerate([('bf8a32','e1b846'),('b89240','eac75e'),('c89d3f','e7b64c')])]
dry_soil=mat('一级旱地 | 沙壤土','9a8250','c1aa73',1.2,bump=.115)
dry_crop=mat('一级旱地 | 作物行','9a9a56','bcba79',2.8,bump=.08)
vegrow=[mat('菜叶 | 苔绿','63783a','92a852',3.3,bump=.08),mat('菜叶 | 翠绿','63864b','97ad5d',3.1,bump=.08),mat('菜叶 | 淡绿','849344','b0b763',3.5,bump=.07)]
shore=mat('水岸 | 湿泥','4b5a42','87936b',1.8,bump=.11)
stone=mat('院落 | 青石','777d72','a8a799',4,bump=.095)
stone2=mat('院落 | 暖灰石板','a09380','c7bdaa',3,bump=.073)
stone_dark=mat('院落 | 水井内壁','343e3b','566059',3,bump=.065)
trunkm=mat('林木 | 树皮','69503b','a28260',3,bump=.07)
bark=mat('桉树 | 浅色树皮','aaa28a','d7ccb8',4,bump=.06)
bamboo_stem=mat('竹子 | 竹秆','698046','9baa66',3,bump=.05)
leaf_m=[mat('林木 | 叶冠 '+str(i+1),a,b,1.65,bump=.11) for i,(a,b) in enumerate([('4e7043','79914f'),('53764c','91a265'),('69854a','a5ab65'),('456648','74945d'),('496947','708f5a'),('6c855b','a5b18b'),('59794a','8fa45f'),('799058','a4aa72')])]
plaster=[mat('民居 | 灰泥 '+str(i+1),a,b,3.7,bump=.07) for i,(a,b) in enumerate([('bfa989','e2cfab'),('ae906d','d4b588'),('b9b098','e2dac4'),('bb9c78','ddc5a3')])]
timber=mat('建筑 | 深色梁柱','4d3628','79523a',5,bump=.027)
wood_light=mat('建筑 | 门窗木料','705039','a47e55',6,bump=.03)
shade=mat('建筑 | 门窗内影','251d19','493327',4,bump=.015)
roofm=[mat('灰瓦 | '+str(i+1),a,b,6.0,bump=.045) for i,(a,b) in enumerate([('394446','5c6664'),('454440','696760'),('4c4c45','717164'),('465252','66716d'),('56493f','817265'),('3d4247','5c6568')])]
capmat=mat('灰瓦 | 瓦脊收边','50575a','737c7d',5.7,bump=.04)
ceramic=mat('院落 | 陶器','886048','b28362',4.2,rough=.44,bump=.025)
blue=mat('水系 | 水面深色','315b56','477e71',1.25,rough=.24,bump=.105,metal=.14)
waterm=mat('水系 | 岸浅水深','355f60',rough=.22,metal=.12)
wn=waterm.node_tree; wbs=wn.nodes.get('Principled BSDF'); wbs.inputs['Specular IOR Level'].default_value=.48
attr=wn.nodes.new('ShaderNodeAttribute'); attr.attribute_name='DepthGradient'
wr=wn.nodes.new('ShaderNodeValToRGB'); wr.color_ramp.elements[0].color=color('789e80'); wr.color_ramp.elements[1].color=color('315d61')
wr.color_ramp.elements.new(.32).color=color('4d8780'); wn.links.new(attr.outputs['Fac'],wr.inputs[0]); wn.links.new(wr.outputs[0],wbs.inputs['Base Color'])
noise=wn.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=2.5; noise.inputs['Detail'].default_value=2
wg=wn.nodes.new('ShaderNodeNewGeometry'); vm=wn.nodes.new('ShaderNodeVectorMath'); vm.operation='MULTIPLY'; vm.inputs[1].default_value=(.34,2.4,1)
wn.links.new(wg.outputs['Position'],vm.inputs[0]); wn.links.new(vm.outputs[0],noise.inputs['Vector'])
wb=wn.nodes.new('ShaderNodeBump'); wb.inputs['Strength'].default_value=.23; wb.inputs['Distance'].default_value=.073
wn.links.new(noise.outputs['Fac'],wb.inputs['Height']); wn.links.new(wb.outputs[0],wbs.inputs['Normal'])


def mesh(name, vs, fs, coll, materials, inds=None, smooth=False, origin=None):
    if origin is None:
        origin = Vector(((min(v[0] for v in vs)+max(v[0] for v in vs))/2, (min(v[1] for v in vs)+max(v[1] for v in vs))/2, (min(v[2] for v in vs)+max(v[2] for v in vs))/2))
    else:
        origin=Vector(origin)
    me=bpy.data.meshes.new(name); me.from_pydata([Vector(v)-origin for v in vs],[],fs); me.update()
    ob=bpy.data.objects.new(name,me); coll.objects.link(ob); ob.location=origin
    for m in materials: me.materials.append(m)
    for i,p in enumerate(me.polygons):
        if inds is not None: p.material_index=inds[i]
        if smooth: p.use_smooth=True
    return ob


def reverse_ok(p):
    return list(p) if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1]))>0 else list(reversed(p))


def outline3(name, p, z, coll, ma, thick=0, side=None, src=None):
    p=reverse_ok(p)
    def f(x,y): return z(x,y) if callable(z) else z
    v=[(x,y,f(x,y)) for x,y in p]; n=len(v); faces=[tuple(range(n))]
    if thick:
        v += [(x,y,f(x,y)-thick) for x,y in p]; faces += [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]+[tuple(reversed(range(n,n*2))) ]
    o=mesh(name,v,faces,coll,[ma]+([side] if side else []),([0]+[1]*(len(faces)-1)) if side else None)
    if src: o['SVG 图元']=src
    return o


def box(name, x,y,z, a,b,h, coll, ma, bevel=0):
    p=[(x-a/2,y-b/2),(x+a/2,y-b/2),(x+a/2,y+b/2),(x-a/2,y+b/2)]
    ob=outline3(name,p,z+h/2,coll,ma,h)
    if bevel:
        mod=ob.modifiers.new('轻微倒角','BEVEL'); mod.width=min(bevel,a*.19,b*.19,h*.22); mod.segments=2
        ob.modifiers.new('加权法线','WEIGHTED_NORMAL')
    return ob


def path_pts(d, steps=9):
    t=re.findall(r'[MLQZ]|[-+]?(?:\d*\.\d+|\d+)',d)
    out=[]; i=0
    while i<len(t):
        c=t[i]; i+=1
        if c=='Z': break
        if c in ('M','L'):
            out.append(tuple(map(float,t[i:i+2]))); i+=2
        elif c=='Q':
            x,y=out[-1]; a,b,h,k=map(float,t[i:i+4]); i+=4
            for j in range(1,steps+1):
                q=j/steps; v=1-q; out.append((v*v*x+2*v*q*a+q*q*h,v*v*y+2*v*q*b+q*q*k))
        else:
            raise ValueError((d,c))
    return out


def xy(p): return ((p[0]-OX)*S,(OY-p[1])*S)
def uv(x,y): return (x/S+OX,OY-y/S)
def pts(el, steps=9): return [xy(p) for p in path_pts(el.get('d'),steps)]

def inside(x,y,p):
    v=False
    for (a,b),(c,d) in zip(p,p[1:]+p[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a: v=not v
    return v


def segdist(x,y,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]; ds=dx*dx+dy*dy
    if not ds: return hypot(x-a[0],y-a[1])
    q=max(0.,min(1.,((x-a[0])*dx+(y-a[1])*dy)/ds)); return hypot(x-a[0]-q*dx,y-a[1]-q*dy)


def distance(x,y,p, closed=True):
    return min(segdist(x,y,a,b) for a,b in zip(p,p[1:]+(p[:1] if closed else [])))


def dense(p, step=1, closed=False):
    out=[]
    for a,b in zip(p,p[1:]+(p[:1] if closed else [])):
        d=hypot(b[0]-a[0],b[1]-a[1]); n=max(1,math.ceil(d/step))
        if d<1e-7: continue
        out+= [(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n)]
    return out if closed else out+p[-1:]


def quadloop(p,n=8):
    out=[]
    for k,q in enumerate(p):
        a=p[k-1]; b=p[(k+1)%len(p)]; u=((a[0]+q[0])/2,(a[1]+q[1])/2); v=((b[0]+q[0])/2,(b[1]+q[1])/2)
        for i in range(n):
            t=i/n; s=1-t; out.append((s*s*u[0]+2*s*t*q[0]+t*t*v[0],s*s*u[1]+2*s*t*q[1]+t*t*v[1]))
    return out


def smoothstep(a,b,t):
    s=max(0.,min(1.,(t-a)/(b-a))); return s*s*(3-2*s)


root=ET.parse(SVG).getroot()
groups={}
for el in root.iter():
    if el.get('data-id'): groups.setdefault(el.get('data-id'), []).extend(el)
tag=lambda e: e.tag.rsplit('}',1)[-1]
body=reverse_ok(quadloop([xy(p) for p in [(1030,1373),(1500,1270),(1638,1160),(1930,1039),(2410,1038),(2940,1028),(3425,1360),(3534,2020),(3534,2130),(3375,2565),(3260,2590),(2950,2490),(2650,2510),(2380,2540),(2260,2675),(2050,2723),(1650,2740),(1190,2740),(1095,2705),(1053,2500),(1045,2250),(1040,2020),(1042,1740)]]))
pond_ids=('e223','e226')
ponds=[reverse_ok(pts(groups[i][0],12)) for i in pond_ids]
pond_edge=[dense(p,1.5,True) for p in ponds]
water_z=[1.88,-.69]
vp=pts(groups['e239'][0]); hill_boundary=pts(groups['e45'][0]); hill_main=pts(groups['u1055'][0],10)
contour_ids=('u1054','u1051','u1053')
ruin_rings=[reverse_ok(pts(groups[i][0],12)) for i in contour_ids]
ruin_center=xy((3090,1840))
LEVEL={1:3.55,2:2.33,3:1.61,4:.69}


def bounds(p, pad=0):
    return min(x for x,y in p)-pad,min(y for x,y in p)-pad,max(x for x,y in p)+pad,max(y for x,y in p)+pad


def within(x,y,b): return b[0]<=x<=b[2] and b[1]<=y<=b[3]


def radial_table(p, center, n=360):
    points=[(x-center[0],y-center[1]) for x,y in p]; out=[]
    for i in range(n):
        theta=2*pi*i/n; u,v=cos(theta),sin(theta); hits=[]
        for (a,b),(c,d) in zip(points,points[1:]+points[:1]):
            x,y=c-a,d-b; det=u*y-v*x
            if abs(det)<1e-9: continue
            t=(a*y-b*x)/det; k=(a*v-b*u)/det
            if t>0 and -1e-8<=k<=1+1e-8: hits.append(t)
        assert hits, (i, center)
        out.append(min(hits))
    return out


ruin_tables=[radial_table(p,ruin_center) for p in ruin_rings]
hill_bb=bounds(hill_boundary); main_bb=bounds(hill_main,12)
pond_bb=[bounds(p,5) for p in ponds]


def hill_height(x,y):
    if not within(x,y,hill_bb) or not inside(x,y,hill_boundary): return 0.
    edge=distance(x,y,hill_boundary)
    u,v=uv(x,y)
    crest=0.
    if within(x,y,main_bb):
        signed=distance(x,y,hill_main)*(1 if inside(x,y,hill_main) else -1)
        crest=(6.8+3.1*exp(-((u-2760)/370)**2-((v-1325)/310)**2)+2.9*exp(-((u-3030)/400)**2-((v-2090)/345)**2))*smoothstep(-6.5,27.,signed)
    return smoothstep(0,12.5,edge)*(1.2+crest)


def ruin_height(x,y,footprint=RUIN_FOOTPRINT_SCALE,relief=RUIN_RELIEF_SCALE):
    dx,dy=x-ruin_center[0],y-ruin_center[1]; r=hypot(dx,dy)/footprint
    if r>23: return 0.
    a=(math.atan2(dy,dx)%(2*pi))*len(ruin_tables[0])/(2*pi); i=int(a); j=(i+1)%len(ruin_tables[0]); q=a-i
    r0,r1,r2=sorted(tab[i]*(1-q)+tab[j]*q for tab in ruin_tables)
    if r>=r0: h=.8*(1-smoothstep(r0,r0+5.4,r))
    elif r>=r1: h=.8+2.2*(1-smoothstep(r1,r0,r))
    elif r>=r2: h=3.0+2.8*(1-smoothstep(r2,r1,r))
    else: h=5.8+1.7*(1-smoothstep(.76*r2,r2,r))
    return h*relief


def rawground(x,y,footprint=RUIN_FOOTPRINT_SCALE,relief=RUIN_RELIEF_SCALE):
    u,v=uv(x,y)
    z=.46+.92*smoothstep(1700,1746,u)+.72*smoothstep(2020,2092,u)+1.22*smoothstep(2220,2258,u)
    terrace_high=smoothstep(1640,1700,u)*(1-smoothstep(1529,1556,v))
    z=z+(3.32-z)*terrace_high
    z+=(2.10-z)*smoothstep(2070,2205,u)*smoothstep(2070,2240,v)*(1-smoothstep(2210,2250,u))
    hill=hill_height(x,y); mound=ruin_height(x,y,footprint,relief)
    base=z+.046*sin(u*.009+v*.006)+.043*cos(v*.012-u*.004)+hill
    if mound>0:
        # Blend to a single flat top; the contour geometry controls the shoulder.
        blend=smoothstep(5.7*relief,7.5*relief,mound)
        base=base*(1-blend)+(3.32+hill_height(*ruin_center))*blend+mound
    return base


def terrain(x,y):
    z=rawground(x,y)
    for p,w,b in zip(ponds,water_z,pond_bb):
        if not within(x,y,b): continue
        if inside(x,y,p): return w-.75
        d=distance(x,y,p)
        z=(w-.07)+(z-(w-.07))*smoothstep(0,2.15 if w>0 else 4.1,d)
    return z


def triangulated(loops, step, level, cname, coll, mas, choose=None):
    outer=loops[0]; lo=min(p[0] for p in outer); hi=max(p[0] for p in outer); bo=min(p[1] for p in outer); to=max(p[1] for p in outer)
    v=[]; e=[]
    for p in loops:
        k=len(v); v.extend(p); e.extend((k+i,k+(i+1)%len(p)) for i in range(len(p)))
    for ix in range(math.ceil(lo/step),math.floor(hi/step)+1):
        for iy in range(math.ceil(bo/step),math.floor(to/step)+1):
            x,y=ix*step,iy*step
            if inside(x,y,outer) and not any(inside(x,y,p) for p in loops[1:]) and all(distance(x,y,p)>.14 for p in loops): v.append((x,y))
    a,_,t,*_=delaunay_2d_cdt(list(map(Vector,v)),e,[],0,1e-6,False)
    fs=[]; inds=[]
    for f in t:
        center=sum((a[j] for j in f),Vector((0,0)))/len(f)
        if not inside(*center,outer) or any(inside(*center,p) for p in loops[1:]): continue
        fs.append(f)
        if choose: inds.append(choose(*center))
    return mesh(cname,[(p.x,p.y,level(*p)) for p in a],fs,coll,mas,inds if choose else None,True)


def ground_mat(x,y): return int(hill_height(x,y)>.45)

terrain_ob=triangulated([body]+pond_edge,1.23,terrain,'连续地形 · 后山与塘口',land,[grass,hill_grass],ground_mat)
terrain_ob['SVG 图元']='e45 / u1055 / u1054 / u1051 / u1053'
for name,mask in [('后山地表',lambda x,y: inside(x,y,hill_boundary)),('寨址凸丘',lambda x,y: ruin_height(x,y)>.15*RUIN_RELIEF_SCALE),('寨址平顶',lambda x,y: ruin_height(x,y)>RUIN_RISE-.002*RUIN_RELIEF_SCALE)]:
    group=terrain_ob.vertex_groups.new(name=name)
    indices=[v.index for v in terrain_ob.data.vertices if mask(v.co.x+terrain_ob.location.x,v.co.y+terrain_ob.location.y)]
    assert indices, name
    group.add(indices,1,'REPLACE')
bs=len(body); bv=[(x,y,terrain(x,y)-.012) for x,y in body]+[(x,y,-2.4) for x,y in body]+[(x*.997,y*.997,-3.62) for x,y in body]
bf=[(k,i,bs+i,bs+k) for i in range(bs) for k in [(i+1)%bs]]+[(bs+k,bs+i,2*bs+i,2*bs+k) for i in range(bs) for k in [(i+1)%bs]]+[tuple(reversed(range(2*bs,3*bs)))]
mesh('地台断面 · 土层',bv,bf,land,[earth,earth_low],[0]*bs+[1]*(bs+1))


def ribbon(name,p,width,z,coll,ma, crown=0, cap=True, spacing=1.1):
    p=dense(p,spacing); v=[]; n=7
    for i,(x,y) in enumerate(p):
        a,b=p[max(0,i-1)],p[min(i+1,len(p)-1)]; dx,dy=b[0]-a[0],b[1]-a[1]; l=max(.0001,hypot(dx,dy))
        for j in range(n):
            t=j/(n-1)*2-1; u=x-dy/l*width*.5*t; v0=y+dx/l*width*.5*t
            h=z(u,v0) if callable(z) else z; v.append((u,v0,h+crown*(1-t*t)))
    f=[(k+j,k+j+n,k+j+n+1,k+j+1) for k in range(0,len(v)-n,n) for j in range(n-1)]
    if cap:
        for i in (0,len(p)-1):
            x,y=p[i]; q=p[1 if i==0 else i-1]; phi=math.atan2(y-q[1],x-q[0]); j=len(v)
            v.append((x,y,(z(x,y) if callable(z) else z)+crown));
            for k in range(9):
                ang=phi-pi/2+k*pi/8; u=x+width*.5*cos(ang); p0=y+width*.5*sin(ang); v.append((u,p0,z(u,p0) if callable(z) else z))
            f.extend((j,j+k+1,j+k+2) for k in range(8))
    return mesh(name,v,f,coll,[ma],smooth=True)


for idx,(p,wi,si) in enumerate(zip(pond_edge,water_z,pond_ids)):
    label=['村边池塘','堰塘'][idx]; n=len(p)
    # Constraint triangles follow the exact sampled SVG perimeter; the outside is open at both ponds.
    o=triangulated([p],1.9 if idx else .64,lambda x,y:wi,label+' · 水面',water,[waterm]); o['SVG 图元']=si
    a=o.data.attributes.new('DepthGradient','FLOAT','POINT')
    for ve,av in zip(o.data.vertices,a.data):
        x,y,_=ve.co+o.location; av.value=min(1.,distance(x,y,p)/(3.2 if idx==0 else 8.6))
    cx=sum(x for x,y in p)/n; cy=sum(y for x,y in p)/n
    outside=[]; inside_pts=[]
    for x,y in p:
        dx,dy=x-cx,y-cy; l=hypot(dx,dy)
        outside.append((x+dx/l*(.64 if idx else .31),y+dy/l*(.64 if idx else .31)))
        inside_pts.append((x-dx/l*(.25 if idx else .14),y-dy/l*(.25 if idx else .14)))
    sv=[(x,y,terrain(x,y)+.035) for x,y in outside]+[(x,y,wi-.12) for x,y in inside_pts]
    mesh(label+' · 湿泥浅岸',sv,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],water,[shore],smooth=True)


def yrows(p, start, step, inset=0):
    y=start
    while y < max(q[1] for q in p)-inset:
        cross=[]
        for a,b in zip(p,p[1:]+p[:1]):
            if (a[1]>y)!=(b[1]>y): cross.append(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]))
        cross.sort()
        for a,b in zip(cross[::2],cross[1::2]):
            if b-a>inset*2: yield (a+inset,b-inset,y)
        y+=step


def row_mesh(name, rows, width, z, ma, coll, n=2.5, height=.05, wave=.035):
    vs=[]; fs=[]; idx=[]
    for k,(a,b,y) in enumerate(rows):
        num=max(1,math.ceil((b-a)/n)); off=len(vs)
        for j in range(num+1):
            x=a+(b-a)*j/num; yy=y+wave*sin(j*1.2+k*2.21)
            for d,h in [(-1,0),(0,height),(1,0)]: vs.append((x,yy+d*width/2,z(x,yy+d*width/2)+h))
        for j in range(num):
            q=off+j*3; fs += [(q,q+3,q+4,q+1),(q+1,q+4,q+5,q+2)]; idx += [k%len(ma)]*2
    if vs: return mesh(name,vs,fs,coll,ma,idx,True)


def inset_poly(p,d):
    # Use a uniform perpendicular offset on the straight edges of the source field outlines.
    q=reverse_ok(p); out=[]
    for i,b in enumerate(q):
        a=q[i-1]; c=q[(i+1)%len(q)]
        e1=Vector((b[0]-a[0],b[1]-a[1])).normalized(); e2=Vector((c[0]-b[0],c[1]-b[1])).normalized()
        n1=Vector((-e1.y,e1.x)); n2=Vector((-e2.y,e2.x)); bis=n1+n2
        off=bis*(d/max(.25,bis.dot(n1)))
        out.append(tuple(Vector(b)+off))
    return out


field_i=0
slope_ids=[]
rice_ids=[]
road_group_id='e220'
roads2=[e for e in groups[road_group_id] if e.get('stroke')=='#ecdcb8']
road_paths=[pts(e) for e in roads2]
road_mask=[(p,float(e.get('stroke-width'))*S/2,bounds(p,4)) for p,e in zip(road_paths,roads2)]
middle_mask=[xy(p) for p in MIDDLE_ROAD_PLAN]
road_mask.append((middle_mask,1.36,bounds(middle_mask,3)))


def near_road(x,y, extra=.18):
    return any(within(x,y,b) and distance(x,y,p,False)<w+extra for p,w,b in road_mask)


for id, items in groups.items():
    e=items[0]; fill=e.get('fill'); stroke=e.get('stroke')
    if tag(e)!='path' or not fill or fill=='none': continue
    p=pts(e)
    if stroke=='#8f8562':
        cx,cy=(sum(a[i] for a in p)/len(p) for i in (0,1)); uu,vv=uv(cx,cy)
        # These three helpers are fully covered by the later village / vegetable artwork.
        if id in ('e33','e37','e41'): continue
        field_i+=1
        level_id=1 if id=='e10' else 4 if id=='u1002' else 3 if uu<2052 else 2
        is_dry=level_id==1; fbase=LEVEL[level_id]-.08
        if not is_dry: rice_ids.append(id)
        bank_field=2150<uu<2249 and vv>1645
        q=inset_poly(p,.23)
        pond_crosses=any(inside(px,py,p) for px,py in ponds[0])
        name=f'{"一级旱地" if is_dry else {2:"二级稻田",3:"三级稻田",4:"四级稻田"}[level_id]} · {id}'
        fmat=dry_soil if is_dry else field_m[0 if id=='u1002' else 1 if id=='e6' else field_i%len(field_m)]
        if bank_field or pond_crosses:
            # Keep the original field edges but cut out the pond rather than draping an n-gon across it.
            def bank_level(x,y):
                if distance(x,y,ponds[0]) < .15: return water_z[0]-.075
                return terrain(x,y)+.11
            ob=triangulated([q]+([pond_edge[0]] if pond_crosses else []),.86,bank_level,name,fields,[fmat])
        else:
            ob=outline3(name,q,fbase+.08,fields,fmat,.59 if id in ('u1002','e6') else .43,terrace)
        ob['SVG 图元']=id; ob['田坝分级']=level_id; ob['目标田面示意标高（米）']=LEVEL[level_id]
        if not bank_field and not pond_crosses:
            spacing=1.4 if is_dry else .87 if id in ('u1002','e6') else .84
            rr=list(yrows(q,min(y for x,y in q)+.42,spacing,.38))
            if id=='u1002':
                xa,xb=xy((1325,0))[0],xy((1555,0))[0]
                ya,yb=xy((0,1810))[1],xy((0,2040))[1]
                rr=[(l,r,y) for a,b,y in rr if min(abs(y-ya),abs(y-yb))>.32 for l,r in [(a,min(b,xa-.27)),(max(a,xa+.27),min(b,xb-.27)),(max(a,xb+.27),b)] if r-l>.45]
            if id=='e6':
                xa=xy((1866,0))[0]; ya,yb=xy((0,1840))[1],xy((0,2070))[1]
                rr=[(l,r,y) for a,b,y in rr if min(abs(y-ya),abs(y-yb))>.30 for l,r in [(a,min(b,xa-.24)),(max(a,xa+.24),b)] if r-l>.45]
            filtered=[]
            for a,b,y in rr:
                start=None; n=max(1,math.ceil((b-a)/.7))
                for j in range(n+1):
                    x=a+(b-a)*j/n; allowed=not near_road(x,y,.31)
                    if allowed and start is None: start=x
                    if start is not None and (not allowed or j==n):
                        end=x if allowed else x-(b-a)/n
                        if end-start>.38: filtered.append((start,end,y))
                        start=None
            row_mesh(('旱作行' if is_dry else '稻苗行')+' · '+id,filtered,.34 if is_dry else .23,lambda x,y:fbase+.086,[dry_crop] if is_dry else cropm,fields,2.8,.11 if is_dry else .094)
    elif stroke in ('#a39a63','#7f9a55'):
        hilly=fill=='#f7c308' or stroke=='#a39a63'
        if hilly: slope_ids.append(id)
        name='后山坡耕地' if hilly else '村旁菜地'; base=lambda x,y: terrain(x,y)+(.065 if hilly else .13)
        ob=triangulated([p],.85,base,name+' · '+id,fields,[slope_soil if hilly else vegsoil]); ob['SVG 图元']=id
        rr=[]
        for part in items[1:]:
            if tag(part)!='path': continue
            a,b=pts(part); x0=min(a[0],b[0]); x1=max(a[0],b[0]); ym=a[1]
            if x1-x0>.58: rr.append((x0+.19,x1-.19,ym))
        ob=row_mesh('耕作行垄 · '+id,rr,.58 if hilly else .45,lambda x,y:base(x,y)+.075,slope_crop if hilly else vegrow,fields,.46,.23 if hilly else .24,.041)
        if ob: ob['SVG 图元']=id
    elif stroke in ('#a8956f','#6b6352','#2f667a'):
        if id=='e239':
            ob=triangulated([p],1.65,lambda x,y:terrain(x,y)+.065,'村落台地',roads,[yardmat]); ob['SVG 图元']=id
        elif stroke=='#a8956f':
            ob=triangulated([p],.95,lambda x,y:terrain(x,y)+.11,'院坝 · '+id,roads,[yardmat]); ob['SVG 图元']=id
        else:
            ob=outline3('放水口' if id=='e231' else '洗衣石板 · '+id,p,lambda x,y:terrain(x,y)+.19,water,stone,.23,src=id)


def surface_bvh(objs):
    verts=[]; faces=[]
    for o in objs:
        offset=len(verts)
        verts.extend(v.co+o.location for v in o.data.vertices)
        faces.extend(tuple(offset+i for i in f.vertices) for f in o.data.polygons)
    return BVHTree.FromPolygons(verts,faces,epsilon=.00001)


# Follow built faces, not just the terrain height function, so the path stays
# exposed at ditch banks, slope triangles, rice terraces and the village apron.
road_surface=surface_bvh([terrain_ob]+[o for o in fields.objects if '田坝分级' in o or o.name.startswith(('后山坡耕地','村旁菜地'))]+[o for o in roads.objects if o.name.startswith(('村落台地','院坝'))])


def built_surface(x,y):
    hit,*_=road_surface.ray_cast((x,y,60),(0,0,-1),100)
    return hit.z if hit is not None else terrain(x,y)


for id, e in ((id,g[0]) for id,g in groups.items()):
    if tag(e)!='path' or e.get('fill')!='none': continue
    if e.get('stroke')=='#8f8562':
        p=pts(e); u=path_pts(e.get('d'))[0][0]; z=LEVEL[4 if u<1710 else 3]
        ribbon('田埂 · '+id,p,.43,lambda x,y: max(z+.025,terrain(x,y)+.08),fields,ridge,.12)['SVG 图元']=id
    if e.get('stroke')=='#8a6f4a':
        p=pts(e,15)
        def trail_z(x,y):
            return built_surface(x,y)+.095
        ribbon('上后坡小路 · 通往寨址',p,.76,trail_z,roads,roadmat,.035,spacing=.54)['SVG 图元']=id


road_names=['绕山泥土公路','进村路','田间横路及北段','四级田坝外缘路','三级与四级田坝间小路','一级旱地南沿小路']
for i,(e,name,p) in enumerate(zip(roads2,road_names,road_paths)):
    w=float(e.get('stroke-width'))*S
    def road_z(x,y,i=i):
        u,v=uv(x,y)
        h=max(built_surface(x,y)+.084,terrain(x,y)+.115)
        if i==5 and 1690<u<2245: h=max(h,LEVEL[1]+.027)
        return h+i*.004
    ribbon(name+' · 路肩',p,w+.38,lambda x,y:road_z(x,y)-.04,roads,roadside,.036,spacing=.75)
    ribbon(name,p,w,road_z,roads,roadmat,.043,spacing=.75)['SVG 图元']=f'{road_group_id} / {i+1}'
    if i in (0,1):
        pp=dense(p,1.05)
        for lane in (-1,1):
            lines=[]
            for j,(x,y) in enumerate(pp):
                a=pp[max(j-1,0)]; b=pp[min(j+1,len(pp)-1)]; dx,dy=b[0]-a[0],b[1]-a[1]; d=max(.001,hypot(dx,dy)); f=w*.24*lane
                lines.append((x-f*dy/d,y+f*dx/d))
            ribbon(name+' · 浅车辙',lines,.12 if i!=1 else .17,lambda x,y:road_z(x,y)+.049,roads,trackmat,.007,False)


def spans(p, ymin, ymax):
    v=dense(p,.4); return [q for q in v if ymin<=uv(*q)[1]<=ymax]

p=pts(groups['e232'][0]); dz=lambda x,y:max(2.34,rawground(x,y)+.115)
for a,b in [(1540,2255),(2280,2302)]:
    pp=spans(p,a,b)
    if len(pp)>1:
        ribbon('灌溉沟 · 湿岸',pp,.58,dz,water,shore,.011)
        ribbon('灌溉沟 · 水槽',pp,.32,lambda x,y:dz(x,y)+.028,water,blue,.009)['SVG 图元']='e232'
# Dropping masonry spillway at the discharge point, modeled where it reaches the large pond.
wx,wy=xy((2044,2319))
for i in range(7):
    px,py=xy((2044,2298+i*3.75)); zz=2.05-i*.39
    box('放水口 · 叠石',px,py,zz,1.12,.51,.31,water,stone,.04)
    box('放水口 · 水槽',px,py-.08,zz+.175,.37,.37,.032,water,blue,.012)


def cylinder(name, mid, r, h, coll, ma, n=16, top=None, bevel=0):
    x,y,z=mid; rt=r if top is None else top
    p=[(x+r*cos(2*pi*i/n),y+r*sin(2*pi*i/n),z-h/2) for i in range(n)]+[(x+rt*cos(2*pi*i/n),y+rt*sin(2*pi*i/n),z+h/2) for i in range(n)]
    f=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))]
    o=mesh(name,p,f,coll,[ma]);
    if bevel:
        m=o.modifiers.new('磨边','BEVEL'); m.width=bevel; m.segments=2
    return o


wx,wy=xy((2211,1946)); wz=terrain(wx,wy)+.10
n=18; ringv=[]
for z,r in [(wz,.72),(wz+.62,.70),(wz+.71,.79),(wz+.89,.79),(wz+.89,.50),(wz+.30,.49)]:
    ringv.extend([(wx+r*cos(2*pi*i/n),wy+r*sin(2*pi*i/n),z) for i in range(n)])
rf=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(5) for i in range(n)]
mesh('村口水井 · 井栏',ringv,rf,details,[stone,stone2,stone_dark],[0]*(2*n)+[1]*(2*n)+[2]*n)['SVG 图元']='e261'
cylinder('村口水井 · 井水',(wx,wy,wz+.33),.488,.028,details,blue,24)
box('村口水井 · 石铺地',wx,wy,wz-.01,2.0,1.86,.095,details,stone,.085)


class Parts:
    def __init__(self): self.v=[]; self.f=[]; self.ids=[]
    def add(self,v,f,mat_id=0):
        n=len(self.v); self.v.extend(v); self.f.extend(tuple(n+i for i in p) for p in f); self.ids.extend([mat_id]*len(f) if isinstance(mat_id,int) else mat_id)
    def box(self,x,y,z,w,d,h,mat_id=0):
        a,b,c=w/2,d/2,h/2
        self.add([(x+i*a,y+j*b,z+k*c) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat_id)
    def tube(self,a,b,r,rt,n=7,mat_id=0):
        a,b=Vector(a),Vector(b); d=(b-a).normalized(); u=d.cross(Vector((.31,.87,.2))).normalized(); v=d.cross(u)
        vs=[tuple(c+u*(rad*cos(2*pi*i/n))+v*(rad*sin(2*pi*i/n))) for c,rad in [(a,r),(b,rt)] for i in range(n)]
        fs=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        self.add(vs,fs,mat_id)
    def shape(self,name,coll,mats,smooth=False,origin=None):
        return mesh(name,self.v,self.f,coll,mats,self.ids,smooth,origin)


oldnames={'u1005':'堂屋','u1006':'祠堂','u1007':'老宅北侧厢房','u1008':'老宅南侧厢房','u1009':'天井北厢房','u1010':'天井南厢房','u1013':'入口北厢房','u1015':'入口南厢房','u1014':'门厅'}
homenames={'u1017':'菜地北民居','u1018':'菜地西民居','u1019':'北侧西民居','u1020':'北侧东民居','u1022':'北侧附屋','u1023':'北侧中民居','e256':'11 号民居'}


def build_house(id,e,ridge_el,index):
    u,v,w,h=[float(e.get(k)) for k in ('x','y','width','height')]
    if id=='e256':
        # Keep the larger footprint; align the rear wall with the two houses beside the vegetable plot.
        neighbor=groups['u1018'][0]
        u=float(neighbor.get('x'))+float(neighbor.get('width'))-w
    cx,cy=xy((u+w/2,v+h/2)); wd,dp=w*S,h*S
    c=old if id in oldnames else homes; classic=c==old; gate=id=='u1014'; hall=id in ('u1005','u1006')
    bn=(oldnames|homenames)[id]
    ridgeline=path_pts(ridge_el.get('d').split(' M')[0]); axis_x=abs(ridgeline[0][1]-ridgeline[-1][1])<.05
    # In roof-local coordinates, U follows the SVG ridge and V spans the two slopes.
    L,D=(wd,dp) if axis_x else (dp,wd)
    base=terrain(cx,cy)+.105
    eave=(3.24 if hall else 2.76 if classic else 2.53+(.22 if w*h>4500 else 0))+(index%4)*.031
    rise=min(3.13,max(.74,D*(.34 if classic else .295)))
    ob=bpy.data.objects.new(bn,None); c.objects.link(ob); ob.location=(cx,cy,base); ob.empty_display_size=.65; ob['SVG 图元']=id; ob['平面图占地（米，推定）']=f'{wd:.2f} × {dp:.2f}'
    bpy.context.view_layer.update()
    base_z=base
    def parent(o):
        o.parent=ob; o.matrix_parent_inverse=ob.matrix_world.inverted(); return o
    def tr(a,b,z): return (cx+a,cy+b,base_z+z) if axis_x else (cx-b,cy+a,base_z+z)
    def bb(n,a,b,z,l,d,h,ma,be=0):
        x,y,z=tr(a,b,z); return parent(box(bn+' · '+n,x,y,z,l if axis_x else d,d if axis_x else l,h,c,ma,be))
    wall=plaster[0 if classic else index%len(plaster)]
    wood=Parts()
    if gate:
        gap=L*.49
        for s in (-1,1):
            a=s*(L+gap)/4
            bb('门廊台基',a,0,.03,(L-gap)/2,D,.24,stone,.055)
            bb('门厅侧墙',a,0,(eave-.17)/2,(L-gap)/2,D-.12,eave-.17,wall,.05)
            for f in (-1,1):
                x=s*(gap/2+.03); y=f*(D/2-.15)
                wood.box(x,y,eave*.51,.22,.24,eave*.98,0)
        bb('穿堂石铺地',0,0,.025,gap,D+.35,.12,stone2,.035)
    else:
        bb('青石台基',0,0,.128,L+.08,D+.08,.37,stone,.055)
        bb('墙体',0,0,eave*.5+.08,L-.14,D-.14,eave-.02,wall,.047)
    for side in (-1,1):
        edge=side*(D/2-.038)
        wood.box(0,edge,eave-.09,L+.06,.15,.23,0)
        if gate: continue
        panel_num=max(1,min(7,round(L/(2.65 if classic else 3.15))))
        facade=True if side==(1 if (not axis_x and classic) else -1) or classic else False
        for j in range(panel_num+1):
            a=(j/panel_num-.5)*(L-.31); wood.box(a,edge,eave*.53,.15,.15,eave*.84,0)
        for k in range(panel_num):
            u0=((k+.5)/panel_num-.5)*(L-.4); is_door=facade and (k==panel_num//2) and (side==-1 or hall)
            if not facade and (k+index)%3==0: continue
            wid=min(1.34,L/panel_num*.55) if is_door else min(.96,L/panel_num*.49)
            z=1.24 if is_door else 1.63; ht=1.88 if is_door else .88
            wood.box(u0,edge+side*.053,z,wid,.104,ht,2)
            for e0 in (-1,1):
                wood.box(u0+e0*wid*.50,edge+side*.118,z,.076,.077,ht+.10,1)
                wood.box(u0,edge+side*.118,z+e0*ht/2,wid+.12,.08,.073,1)
            for j in (-1,0,1): wood.box(u0+j*wid*.23,edge+side*.124,z,.035,.044,ht,1)
            if not is_door:
                wood.box(u0,edge+side*.125,z,wid,.05,.042,1)
            elif hall or (classic and panel_num>=2):
                for k1 in (0,1):
                    zz=.055+k1*.085; bb('青石踏步',u0,side*(D/2+.21-k1*.09),zz,wid+.46,.54-k1*.13,.11,stone,.025)
    nv=[tr(*p) for p in wood.v]; wood.v=nv
    parent(wood.shape(bn+' · 梁柱与门窗',c,[timber,wood_light,shade]))
    A=L/2+.19; B=D/2+.24
    roofspan=Parts()
    for s in (-1,1):
        x=s*(L/2-.069)
        roofspan.add([tr(x,-D/2+.065,eave-.045),tr(x,D/2-.065,eave-.045),tr(x,0,eave+rise)],[(0,1,2) if s==1 else (2,1,0)],0)
    parent(roofspan.shape(bn+' · 山墙',c,[wall]))
    def roof(u,t):
        f=abs(t)/B
        return eave+rise*(1-f**.79)+.24*(abs(u)/A)**7*(.35+.65*f)
    U=max(4,math.ceil(L/.62)); V=max(5,math.ceil(B/.34)); tile=Parts()
    for s in (-1,1):
        for i in range(U):
            a=-A+2*A*i/U; b=-A+2*A*(i+1)/U; m=(a+b)/2
            shadeid=(index+R.choices([0,1,2,3,4,5],[65,12,8,8,3,4])[0])%6
            for j in range(V):
                t=s*B*j/V; q=s*B*(j+1)/V
                vt=[tr(u,z,roof(u,z)+k) for z,k0 in [(t,.034),(q,.014)] for u,k in [(a,k0),(m,k0+.054),(b,k0)]]
                ff=[(0,1,4,3),(1,2,5,4)]
                if s<0: ff=[tuple(reversed(f)) for f in ff]
                tile.add(vt,ff,shadeid if R.random()<.86 else (shadeid+1)%6)
        for j in range(V):
            for u in (-A,A):
                t=s*B*j/V; q=s*B*(j+1)/V
                tile.tube(tr(u,t,roof(u,t)+.045),tr(u,q,roof(u,q)+.045),.062,.053,6,6)
    rr=[tr(-A+2*A*k/(U*2),0,roof(-A+2*A*k/(U*2),0)+.115) for k in range(U*2+1)]
    for a,b in zip(rr,rr[1:]): tile.tube(a,b,.106 if classic else .071,.10 if classic else .069,7,6)
    if hall or gate:
        for s in (-1,1):
            x=s*A
            tile.tube(tr(x-s*.42,0,roof(x,0)+.06),tr(x+s*.10,0,roof(x,0)+.33),.13,.071,7,6)
    roofob=parent(tile.shape(bn+' · 双坡瓦顶与瓦脊',c,roofm+[capmat])); mod=roofob.modifiers.new('瓦面厚度','SOLIDIFY'); mod.thickness=.037


for i,(id,items) in enumerate((g for g in groups.items() if tag(g[1][0])=='rect')):
    build_house(id,items[0],items[1],i)


for name,rect in [('老宅 · 晒坝',(2304,1768,2394,1926)),('祠堂前 · 天井',(2442,1818,2494,1876))]:
    xa,ya,xb,yb=rect; p=[xy(t) for t in [(xa,ya),(xb,ya),(xb,yb),(xa,yb)]]
    z=lambda x,y:terrain(x,y)+.135
    triangulated([p],.8,z,name,details,[yardmat])
    x,y=xy(((xa+xb)/2,(ya+yb)/2)); slabs=Parts()
    for row in range(-2,3):
        for j in range(-1,2):
            sx=x+row*.93; sy=y+j*.62
            slabs.box(sx,sy,z(sx,sy)+.018,.87,.57,.11,(row+j)%2)
    slabs.shape(name+' · 零散青石铺装',details,[stone,stone2])
    for s in (-1,1):
        dx=x+(xb-xa)*S*.26*s; dy=y+(yb-ya)*S*.28*s
        zz=z(dx,dy); cylinder(name+' · 陶缸',(dx,dy,zz+.33),.38,.56,details,ceramic,12,top=.43,bevel=.03)
        cylinder(name+' · 陶缸口',(dx,dy,zz+.625),.37,.075,details,stone_dark,12,top=.37)


# Compact hand-layered tree prototypes, shared across forest objects for editability.
phi=(1+sqrt(5))/2
ico_v=[(-1,phi,0),(1,phi,0),(-1,-phi,0),(1,-phi,0),(0,-1,phi),(0,1,phi),(0,-1,-phi),(0,1,-phi),(phi,0,-1),(phi,0,1),(-phi,0,-1),(-phi,0,1)]
ico_f=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]


def clump(p,x,y,z,a,b,h,index,detail=False):
    verts=[Vector(v).normalized() for v in ico_v]; faces=ico_f
    if detail:
        cache={}; faces=[]
        def mid(i,j):
            k=tuple(sorted((i,j)))
            if k not in cache:
                cache[k]=len(verts); verts.append((verts[i]+verts[j]).normalized())
            return cache[k]
        for i,j,k in ico_f:
            u,v,w=mid(i,j),mid(j,k),mid(k,i); faces.extend([(i,u,w),(u,j,v),(u,v,w),(w,v,k)])
    q=R.uniform(0,2*pi); out=[]
    for u,v,w in verts:
        jitter=R.uniform(.83,1.15)
        out.append((x+(cos(q)*u*a-sin(q)*v*b)*jitter,y+(sin(q)*u*a+cos(q)*v*b)*jitter,z+w*h*jitter))
    p.add(out,faces,index)


def pine_crown(parts,z,rad,h,mat_id,ang,segments=10):
    vv=[]
    for t,w in [(0,.52),(.10,1),(.30,.82),(.58,.58),(.84,.27),(1,.025)]:
        for k in range(segments):
            a=k*2*pi/segments+ang+t*.08; r=rad*w*R.uniform(.86,1.13); vv.append((cos(a)*r,sin(a)*r,z+t*h+R.uniform(-.055,.055)))
    ff=[(j*segments+i,j*segments+(i+1)%segments,(j+1)*segments+(i+1)%segments,(j+1)*segments+i) for j in range(5) for i in range(segments)]
    ff.extend([tuple(reversed(range(segments))),tuple(range(5*segments,6*segments))]); parts.add(vv,ff,mat_id)


def prototype(kind,i):
    p=Parts(); rr=random.Random(i*19+len(kind)); leaf=lambda offset=0: 2+(i+offset)%len(leaf_m)
    if kind=='pine':
        h=rr.uniform(3.6,5.6); p.tube((0,0,0),(.04,.03,h*.95),.14,.038,8,0)
        for j in range(4): pine_crown(p,h*(.20+j*.15),h*(.237-j*.041),h*(.44-j*.05),leaf(j%2+3),i+j*.55)
    elif kind=='bamboo':
        for j in range(6):
            d=j*2*pi/6; cx,cy=.36*cos(d),.33*sin(d); h=rr.uniform(2.65,4.85); dx,dy=.30*cos(d+.6),.27*sin(d+.6)
            p.tube((cx,cy,0),(cx+dx,cy+dy,h),.045,.019,6,1)
            for k in range(3):
                z=h*(.58+.16*k); bx=cx+dx*z/h; by=cy+dy*z/h
                p.tube((bx,by,z),(bx+.45*cos(d+k),by+.39*sin(d+k),z+.30),.025,.01,5,1)
                clump(p,bx+.50*cos(d+k),by+.45*sin(d+k),z+.30,.53,.26,.28,leaf(2+k))
    elif kind=='euc':
        h=9.0+rr.uniform(-.5,.7); p.tube((0,0,0),(.19,-.22,h*.70),.33,.12,10,1)
        for j in range(8):
            a=j*2.399; lr=rr.uniform(.75,2.0); xx,yy=lr*cos(a),lr*sin(a); zz=h*rr.uniform(.64,.96)
            p.tube((.12,-.10,h*.54),(xx,yy,zz),.13,.029,7,1)
            clump(p,xx,yy,zz,rr.uniform(.8,1.50),rr.uniform(.7,1.2),.58,leaf(5+j%2),True)
            clump(p,xx+.16,yy+.31,zz+.55,.80,.83,.51,leaf(5+j%3),True)
    else:
        h=rr.uniform(3.0,4.65); p.tube((.02,0,0),(.13,-.05,h*.69),.22,.08,8,0)
        for j in range(7):
            a=j*2.399; l=rr.uniform(.50,1.28); xx,yy=l*cos(a),l*sin(a); zz=h*rr.uniform(.66,.91)
            p.tube((.04,0,h*.33),(xx,yy,zz),.10,.025,6,0)
            clump(p,xx,yy,zz,rr.uniform(.63,1.16),rr.uniform(.66,1.09),rr.uniform(.53,.91),leaf(j%3),True)
        clump(p,.05,-.1,h*.96,.94,.9,.77,leaf(2),True)
    data=bpy.data.meshes.new(f'{kind} prototype {i}'); data.from_pydata(p.v,[],p.f); data.update()
    for m in [trunkm,bark if kind=='euc' else bamboo_stem]+leaf_m: data.materials.append(m)
    for poly,j in zip(data.polygons,p.ids): poly.material_index=j; poly.use_smooth=True
    return data


protos={k:[prototype(k,i) for i in range(n)] for k,n in [('tree',8),('pine',7),('bamboo',4),('euc',2)]}
vegetation_n=Counter()


def plant(kind,x,y,size=1,id=None):
    names={'tree':'阔叶树','pine':'山松','euc':'大桉树','bamboo':'竹丛'}; vegetation_n[kind]+=1
    o=bpy.data.objects.new(f'{names[kind]} · {id or format(vegetation_n[kind],"03d")}',R.choice(protos[kind])); plants.objects.link(o)
    o.location=(x,y,terrain(x,y)-.045); o.rotation_euler.z=R.uniform(0,2*pi); o.scale=(size*R.uniform(.90,1.08),size*R.uniform(.90,1.08),size)
    if id: o['SVG 图元']=id
    return o


for id,items in groups.items():
    e=items[0]; f=e.get('fill'); typ=tag(e)
    if typ=='circle' and f in ('#7fa56a','#6f9a5c') and id!='e261':
        x,y=xy((float(e.get('cx')),float(e.get('cy')))); rad=float(e.get('r')); is_e=f=='#6f9a5c'; plant('euc' if is_e else 'tree',x,y,1.04 if is_e else .59+.059*rad,id)
    elif typ=='path' and f in ('#7fa56a','#5d8759'):
        vv=path_pts(e.get('d')); x,y=xy((sum(v[0] for v in vv)/len(vv),sum(v[1] for v in vv)/len(vv)))
        plant('pine' if f=='#7fa56a' else 'bamboo',x,y,R.uniform(.73,1.09),id)
# Keep only the explicit symbols and the groves marked by the revised plan.
for gid in ('u1047','u1048','u1060','u1062'):
    el=groups[gid][0]; u,v=float(el.get('x')),float(el.get('y'))
    for i in range(8 if gid in ('u1060','u1062') else 5):
        a=2.399*i; r=5.4*sqrt(i); x,y=xy((u+cos(a)*r,v+sin(a)*r*1.40))
        if not near_road(x,y) and not any(inside(x,y,p) for p in ponds): plant('bamboo',x,y,R.uniform(.73,1.045),gid)


# Add a sparse edge of bank grasses and small stones; each pond stays unobstructed.
for ii,p in enumerate(pond_edge):
    cl=Parts(); gv=[]; gf=[]; ci=[]
    ctr=Vector((sum(x for x,y in p)/len(p),sum(y for x,y in p)/len(p)))
    for j,(x,y) in enumerate(p):
        if R.random()>(.25 if ii else .3): continue
        d=(Vector((x,y))-ctr).normalized(); x+=d.x*R.uniform(.26,.83); y+=d.y*R.uniform(.26,.83); z=terrain(x,y)
        if ii==0 and uv(x,y)[0]>2202 and 1698 < uv(x,y)[1] < 1750: continue
        if ii==1 and 2034<uv(x,y)[0]<2060 and uv(x,y)[1]<2332: continue
        if R.random() < .30:
            k=R.uniform(.14,.34); clump(cl,x,y,z-.025,k,k*.80,k*.51,j%2)
        else:
            for k in range(R.randrange(3,8)):
                a=R.uniform(0,2*pi); l=R.uniform(.035,.28); xx=x+cos(a)*l; yy=y+sin(a)*l; h=R.uniform(.13,.48); w=R.uniform(.015,.042); n=len(gv)
                gv.extend([(xx-w*sin(a),yy+w*cos(a),z-.02),(xx+w*sin(a),yy-w*cos(a),z-.02),(xx+cos(a)*.13,yy+sin(a)*.13,z+h)]); gf.append((n,n+1,n+2)); ci.append(k%3)
    if cl.v: cl.shape(('村边池塘','堰塘')[ii]+' · 岸石',water,[stone,stone2])
    if gv: mesh(('村边池塘','堰塘')[ii]+' · 岸边水草',gv,gf,plants,cropm,ci)


# Optional packed source overlay; excluded from rendering and hidden by default.
img=bpy.data.images.load(str(PNG),check_existing=True); img.pack()
image_empty=bpy.data.objects.new('原平面图 PNG · 约略配准（顶视对照）',None); ref.objects.link(image_empty)
image_empty.empty_display_type='IMAGE'; image_empty.data=img
# Registration from matching the revised PNG's house/embankment edges to the SVG.
origin=xy((941.,980.5)); image_empty.location=(origin[0],origin[1],28)
image_empty.empty_image_offset=(0,-1); image_empty.empty_display_size=img.size[0]/.804*S
image_empty.color[3]=.66; image_empty.show_empty_image_orthographic=True; image_empty.show_empty_image_perspective=False; image_empty.hide_render=True
ref.hide_render=True; ref.hide_viewport=True


def orient(o,pos,target):
    o.location=pos; o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()


def camera(name,target,direction,scale):
    d=bpy.data.cameras.new(name); o=bpy.data.objects.new(name,d); shots.objects.link(o)
    orient(o,Vector(target)+Vector(direction),target); d.type='ORTHO'; d.ortho_scale=scale; d.clip_end=1400
    return o


def light(name, kind, pos, target, power, tint, size):
    d=bpy.data.lights.new(name,kind); d.energy=power; d.color=tint
    if kind=='AREA': d.shape='DISK'; d.size=size
    if kind=='SUN': d.angle=size
    o=bpy.data.objects.new(name,d); shots.objects.link(o); orient(o,pos,target)
    return o


long=camera('01 · 全村鸟瞰',(*xy((2251,1885)),3.0),(-62,-175,245),317)
close=camera('02 · 老宅、池塘与菜地',(*xy((2340,1891)),4.3),(-53,-58,88),85)
flat=camera('03 · 正俯视布局',(*xy((2280,1883)),0),(0,0,310),302)
flat.rotation_euler=(0,0,0)
light('日光 · 斜照','SUN',(-78,-110,155),(30,18,0),3.15,(1,.918,.795),.097)
light('柔和天光','AREA',(45,45,128),(0,0,0),49000,(.79,.88,1),116)
world=bpy.data.worlds.new('柔光环境'); world.use_nodes=True; scene.world=world
world.node_tree.nodes.get('Background').inputs[0].default_value=(.41,.46,.55,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.48
floor=outline3('影棚底色 · 仅渲染',[(-1700,-1700),(1700,-1700),(1700,1700),(-1700,1700)],-3.67,shots,studio)
floor.hide_set(True)
scene.camera=long
scene.render.engine='CYCLES'; scene.cycles.samples=27; scene.cycles.use_denoising=True
scene.cycles.diffuse_bounces=3; scene.cycles.glossy_bounces=3; scene.cycles.max_bounces=6
scene.render.image_settings.file_format='PNG'; scene.render.resolution_x=1650; scene.render.resolution_y=1130
scene.render.resolution_percentage=100; scene.render.film_transparent=False
scene.view_settings.view_transform='AgX'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        s=area.spaces.active; s.shading.type='SOLID'; s.shading.color_type='MATERIAL'; s.shading.light='STUDIO'
        s.shading.studio_light='paint.sl'; s.shading.show_shadows=False; s.shading.show_cavity=False; s.overlay.show_overlays=False
        s.clip_end=1300
        s.region_3d.view_location=(*xy((2251,1885)),0); s.region_3d.view_distance=310
        s.region_3d.view_rotation=long.rotation_euler.to_quaternion(); s.region_3d.view_perspective='CAMERA'
scene.render.filepath='//'+OVERVIEW
bpy.context.view_layer.update()
assert len(add_middle_road(scene).data.polygons)>2000
look=apply_sky_and_ochre(scene)
print('VILLAGE_LOOK',look,flush=True)
assert len(oldnames)==sum(o.type=='EMPTY' for o in old.objects)
assert len(homenames)==sum(o.type=='EMPTY' for o in homes.objects)
assert all(any(o.get('SVG 图元')==pid for o in water.objects) for pid in pond_ids)
assert len(roads2)==6 and len(slope_ids)==9 and len(rice_ids)==15, (len(roads2),len(slope_ids),len(rice_ids))
assert {o.get('田坝分级') for o in fields.objects if '田坝分级' in o}=={1,2,3,4}
assert all(inside(*xy(p),body) for p in [(1100,1810),(3470,2060),(2920,1080),(1160,2635),(3150,2190)])
print('VILLAGE_STATS',len(scene.objects),len(oldnames),len(homenames),field_i,len(slope_ids),dict(vegetation_n),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
if '--preview' in sys.argv:
    scene.render.resolution_percentage=60; scene.cycles.samples=12
    scene.render.filepath=str(BASE/OVERVIEW); bpy.ops.render.render(write_still=True)
elif '--model-only' not in sys.argv:
    scene.render.filepath=str(BASE/OVERVIEW); bpy.ops.render.render(write_still=True)
    scene.camera=close; scene.render.resolution_x=1320; scene.render.resolution_y=950
    scene.render.filepath=str(BASE/DETAIL); bpy.ops.render.render(write_still=True)
    scene.camera=flat; scene.render.resolution_x=1550; scene.render.resolution_y=1090
    scene.render.filepath=str(BASE/TOP); bpy.ops.render.render(write_still=True)

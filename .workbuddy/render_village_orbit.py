# -*- coding: utf-8 -*-
import bpy
from pathlib import Path
import hashlib
import json
import sys

root=Path(__file__).resolve().parent.parent
new=root/'故乡小村_环游还原版.blend'
old=root/'故乡小村_寨址调整版.blend'

def protected(s):
    terrain=s.objects['连续地形 · 后山与塘口']
    roots={o.name:tuple(o.matrix_world.translation) for o in s.objects if o.type=='EMPTY' and len(o.children)>0 and o.get('SVG 图元')}
    vv=[tuple(v.co) for v in terrain.data.vertices]
    top=terrain.vertex_groups['寨址平顶'].index
    z=[(terrain.matrix_world@v.co).z for v in terrain.data.vertices if any(g.group==top for g in v.groups)]
    mats=[o.name for o in s.objects if o.name in ['穿过田野的泥土路 · 南北向','村边池塘 · 水面','堰塘 · 水面','灌溉沟 · 水槽']]
    return roots,vv,z,sorted(mats)

if '--verify' in sys.argv:
    bpy.ops.wm.open_mainfile(filepath=str(old)); before=protected(bpy.context.scene)
    sha=hashlib.sha256(old.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(new)); s=bpy.context.scene; after=protected(s)
    assert before==after and len(after[0])==16 and len(after[3])==4
    assert max(after[2])-min(after[2])<.00001
    assert s.camera and s.camera.type=='CAMERA' and s.camera.animation_data.action and s.camera.data.animation_data.action and s.frame_end==121 and s.render.fps==24
    assert {'程序生成 · 插画纸纹','村庄平面图.png'}.issubset({i.name for i in bpy.data.images if i.packed_file})
    assert s.compositing_node_group and any(n.bl_idname=='ShaderNodeMix' for n in s.compositing_node_group.nodes)
    s.frame_set(1); a=s.camera.location.copy(); s.frame_set(121); delta=round((a-s.camera.location).length,2)
    print('VERIFY',json.dumps({'original_sha256':sha,'building_roots':len(after[0]),'terrain_vertices':len(after[1]),'mound_top':len(after[2]),'scene_objects':len(s.objects),'camera_motion_m':delta,'length_frames':s.frame_end,'fps':s.render.fps,'res':[s.render.resolution_x,s.render.resolution_y],'blend_bytes':new.stat().st_size},ensure_ascii=False),flush=True)
else:
    assert Path(bpy.data.filepath).resolve()==new.resolve()
    s=bpy.context.scene
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX'; p.refresh_devices()
    assert any(d.type=='OPTIX' for d in p.devices)
    for d in p.devices: d.use=d.type=='OPTIX'
    s.cycles.device='GPU'; s.render.use_persistent_data=True
    if '--stills' in sys.argv:
        s.cycles.samples=36; s.render.resolution_percentage=100
        s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.compression=42
        for f,name in [(1,'故乡小村_环游还原版_田坝全景.png'),(121,'故乡小村_环游还原版_晒坝近景.png')]:
            s.frame_set(f); s.render.filepath=str(root/name); bpy.ops.render.render(write_still=True)
    else:
        s.render.resolution_percentage=80; s.cycles.samples=10; s.cycles.adaptive_threshold=.065
        r=s.render; r.image_settings.media_type='VIDEO'; r.ffmpeg.format='MPEG4'; r.ffmpeg.codec='H264'; r.ffmpeg.constant_rate_factor='HIGH'; r.ffmpeg.audio_codec='NONE'; r.use_file_extension=False
        r.filepath=str(root/'故乡小村_环游还原版.mp4'); bpy.ops.render.render(animation=True)

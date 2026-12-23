# -*- coding: utf-8 -*-
"""把 scene.json 注入 editor_template.html，生成单文件编辑器 village_editor.html。"""
import io
import json

scene = json.load(io.open("scene.json", encoding="utf-8"))
tpl = io.open("editor_template.html", encoding="utf-8").read()
data = json.dumps(scene, ensure_ascii=False, separators=(",", ":"))
assert "</script" not in data
assert "__SCENE_JSON__" in tpl
out = tpl.replace("__SCENE_JSON__", data)
io.open("village_editor.html", "w", encoding="utf-8").write(out)
print("village_editor.html", len(out), "bytes,", len(scene["elements"]), "elements")

# -*- coding: utf-8 -*-
"""生成 _export.html：载入编辑器后把导出的 SVG 写进 DOM，供 --dump-dom 取出做视觉校验。"""
import io

src = io.open("village_editor.html", encoding="utf-8").read()
EXTRA = r"""
<pre id="svgout"></pre>
<script>
window.addEventListener('load', function(){
  setTimeout(function(){
    document.getElementById('svgout').textContent = window.VILLAGE_EDITOR.standaloneSVG();
    document.title = 'export ready';
  }, 300);
});
</script>
"""
io.open("_export.html", "w", encoding="utf-8").write(src.replace("</body>", EXTRA + "</body>"))
print("_export.html written")

# -*- coding: utf-8 -*-
"""给编辑器生成一份带自测脚本的副本，用无头 Chrome 跑一遍交互回归。

用法：python make_selftest.py  ->  _selftest.html（跑完截图看结果）
"""
import io

src = io.open("village_editor.html", encoding="utf-8").read()

TEST = r"""
<div id="selftest" style="position:fixed;left:160px;top:44px;z-index:99;background:#fff;border:2px solid #333;padding:8px 10px;font:12px/1.5 monospace;white-space:pre;max-width:900px"></div>
<script>
window.addEventListener('load', function(){
  setTimeout(function(){
    var out=[], ok=0, bad=0;
    function log(s){ out.push(s); }
    function check(name, cond, extra){ if(cond){ ok++; log('PASS '+name+(extra?'  '+extra:'')); } else { bad++; log('FAIL '+name+(extra?'  '+extra:'')); } }
    var svg=document.getElementById('svg'), vp=document.getElementById('viewport');
    var E=window.VILLAGE_EDITOR;
    function sc(){ return E.getScene(); }
    function count(){ return sc().elements.length; }
    function toClient(x,y){ var p=svg.createSVGPoint(); p.x=x; p.y=y; var q=p.matrixTransform(vp.getScreenCTM()); return {x:q.x,y:q.y}; }
    function fire(type,x,y,opt){ opt=opt||{}; var c=toClient(x,y);
      var el = opt.on || document.elementFromPoint(c.x,c.y) || svg;
      el.dispatchEvent(new MouseEvent(type,{bubbles:true,cancelable:true,clientX:c.x,clientY:c.y,button:0,shiftKey:!!opt.shift,ctrlKey:!!opt.ctrl,metaKey:!!opt.ctrl}));
      return el; }
    function drag(x0,y0,x1,y1,opt){ fire('mousedown',x0,y0,opt); fire('mousemove',(x0+x1)/2,(y0+y1)/2,opt); fire('mousemove',x1,y1,opt); fire('mouseup',x1,y1,opt); }
    function find(pred){ return sc().elements.filter(pred)[0]; }
    function boxOf(e){ if(e.pts){ var xs=e.pts.map(function(p){ return p[0]; }), ys=e.pts.map(function(p){ return p[1]; });
        return {x:Math.min.apply(null,xs), y:Math.min.apply(null,ys), w:Math.max.apply(null,xs)-Math.min.apply(null,xs), h:Math.max.apply(null,ys)-Math.min.apply(null,ys)}; }
      return {x:e.x,y:e.y,w:e.w,h:e.h}; }
    function overlap(a,b){ return !(a.x+a.w<=b.x || b.x+b.w<=a.x || a.y+a.h<=b.y || b.y+b.h<=a.y); }

    try{
      check('初始对象数=333', count()===333, 'count='+count());
      check('无脚本错误', document.getElementById('err').style.display!=='block', document.getElementById('err').textContent);

      // 1) 选中 1 号民居并拖动
      var h=find(function(e){ return e.type==='house' && e.badge==='1'; });
      var hx=h.x, hy=h.y;
      fire('mousedown',hx+20,hy+15); fire('mouseup',hx+20,hy+15);
      check('点击选中房屋', document.getElementById('props').textContent.indexOf('已选 1 个对象')>=0);
      drag(hx+20,hy+15,hx+70,hy+45);
      var h2=find(function(e){ return e.type==='house' && e.badge==='1'; });
      check('拖动房屋 +50/+30', Math.abs(h2.x-(hx+50))<0.6 && Math.abs(h2.y-(hy+30))<0.6, 'x='+h2.x+' y='+h2.y);

      // 2) 撤销 / 重做
      document.querySelector('[data-top="undo"]').click();
      var h3=find(function(e){ return e.type==='house' && e.badge==='1'; });
      check('撤销恢复位置', Math.abs(h3.x-hx)<0.6 && Math.abs(h3.y-hy)<0.6, 'x='+h3.x+' y='+h3.y);
      document.querySelector('[data-top="redo"]').click();
      var h4=find(function(e){ return e.type==='house' && e.badge==='1'; });
      check('重做再次移动', Math.abs(h4.x-(hx+50))<0.6, 'x='+h4.x);
      document.querySelector('[data-top="undo"]').click();

      // 3) 房屋工具：拖出一个矩形
      var n0=count();
      E.setTool('house');
      drag(700,900,780,940);
      check('房屋工具新增 1 个', count()===n0+1, 'count='+count());
      var nh=sc().elements[sc().elements.length-1];
      check('新房屋尺寸 80x40', Math.abs(nh.w-80)<0.6 && Math.abs(nh.h-40)<0.6, nh.w+'x'+nh.h);

      // 4) 多边形工具：三点 + 双击结束
      n0=count(); E.setTool('poly');
      fire('mousedown',700,1000); fire('mouseup',700,1000);
      fire('mousedown',800,1000); fire('mouseup',800,1000);
      fire('mousedown',750,1080); fire('mouseup',750,1080);
      fire('dblclick',750,1080);
      check('多边形工具新增 1 个', count()===n0+1, 'count='+count());
      var np=sc().elements[sc().elements.length-1];
      check('多边形 3 个顶点', np.type==='poly' && np.pts.length===3, 'pts='+(np.pts||[]).length);

      // 5) 文字工具
      n0=count(); E.setTool('text');
      fire('mousedown',700,1150); fire('mouseup',700,1150);
      check('文字工具新增 1 个', count()===n0+1, 'count='+count());

      // 6) 道路工具
      n0=count(); E.setTool('road');
      fire('mousedown',700,1200); fire('mouseup',700,1200);
      fire('mousedown',850,1250); fire('mouseup',850,1250);
      fire('dblclick',850,1250);
      check('道路工具新增 1 个', count()===n0+1, 'count='+count());

      // 7) 属性面板改文字内容
      var t=find(function(e){ return e.type==='text' && e.text==='文字'; });
      E.setTool('select');
      fire('mousedown',t.x,t.y-4); fire('mouseup',t.x,t.y-4);
      var inp=document.querySelector('#props [data-key="text"]');
      check('选中文字后出现内容输入框', !!inp);
      if(inp){ inp.value='测试文字'; inp.dispatchEvent(new Event('input',{bubbles:true}));
        check('改内容生效', find(function(e){ return e.type==='text' && e.text==='测试文字'; })!==undefined); }

      // 8) 复制 / 删除
      n0=count();
      document.querySelector('[data-act="dup"]').click();
      check('复制 +1', count()===n0+1, 'count='+count());
      document.querySelector('[data-act="del"]').click();
      check('删除 -1', count()===n0, 'count='+count());

      // 9) 四合院大门朝向
      var cp=find(function(e){ return e.type==='compound'; });
      E.setTool('select');
      fire('mousedown',cp.x+5,cp.y+5); fire('mouseup',cp.x+5,cp.y+5);
      var sel=document.querySelector('#props [data-key="gate"]');
      check('选中四合院出现朝向下拉', !!sel);
      if(sel){ sel.value='S'; sel.dispatchEvent(new Event('change',{bubbles:true}));
        var cp2=find(function(e){ return e.type==='compound'; });
        check('朝向改为南', cp2.gate==='S', 'gate='+cp2.gate);
        var sv=E.standaloneSVG();
        check('导出 SVG 含四合院', sv.indexOf('后堂')>=0 && sv.indexOf('clip-path')>=0, 'len='+sv.length); }

      // 10) 导出 SVG 结构
      var s=E.standaloneSVG();
      check('导出 SVG 完整', s.indexOf('<svg')===0 && s.indexOf('</svg>')>0 && s.length>20000, 'len='+s.length);

      // 11) 顶点编辑：拖动多边形顶点
      var poly=find(function(e){ return e.type==='poly' && e.pts.length===3; });
      var p0=poly.pts[0].slice();
      fire('mousedown',poly.pts[0][0],poly.pts[0][1]); fire('mouseup',poly.pts[0][0],poly.pts[0][1]);
      var hd=document.querySelector('#overlay [data-h="v:0"]');
      check('出现顶点手柄', !!hd);
      if(hd){ var c=toClient(p0[0],p0[1]);
        hd.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:c.x,clientY:c.y,button:0}));
        fire('mousemove',p0[0]+40,p0[1]+20); fire('mouseup',p0[0]+40,p0[1]+20);
        var poly2=find(function(e){ return e.type==='poly' && e.pts.length===3; });
        check('拖动顶点生效', Math.abs(poly2.pts[0][0]-(p0[0]+40))<0.6, 'x='+poly2.pts[0][0]); }

      // 12) 图层显隐
      var el0=sc().elements[0];
      var row=document.querySelector('#layers .row[data-id="'+el0.id+'"]');
      check('图层列表有条目', !!row);
      if(row){ row.querySelector('[data-act="vis"]').click();
        check('隐藏图层生效', el0.visible===false);
        row=document.querySelector('#layers .row[data-id="'+el0.id+'"]');
        row.querySelector('[data-act="vis"]').click();
        check('再点恢复显示', el0.visible===true); }

      // 14) 四合院模板拆解为可编辑图元
      var cpE=find(function(e){ return e.type==='compound'; });
      E.setSel([cpE.id]);
      E.explodeSelection();
      var gy=sc().elements.filter(function(e){ return e.type==='poly' && e.kind==='yard' && e.gate; });
      var ct=sc().elements.filter(function(e){ return e.type==='poly' && e.kind==='court'; });
      var hs2=sc().elements.filter(function(e){ return e.type==='house' && e.group && e.label; });
      check('拆解后模板已移除', !find(function(e){ return e.type==='compound'; }));
      check('拆解出 1 院墙 + 2 天井', gy.length===1 && ct.length===2, 'yard='+gy.length+' court='+ct.length);
      check('拆解出 7 栋带屋内名称的房屋', hs2.length===7, 'houses='+hs2.length);
      var gid0=(ct[0]||{}).group, mem0=gid0? sc().elements.filter(function(e){ return e.group===gid0; }).length : -1;
      check('拆解结果自动编成一组(12)', mem0===12, 'members='+mem0);
      var mt=hs2.filter(function(e){ return e.label==='门厅'; })[0];
      check('门厅不是 2px 细条', !!mt && mt.w>5, mt? mt.w+'x'+mt.h : 'none');

      // 15) 组感知选中 / 双击进入编组 / Esc 退出
      var node=document.querySelector('#scene g[data-id="'+mt.id+'"]');
      fire('mousedown', mt.x+mt.w/2, mt.y+mt.h/2, {on:node}); fire('mouseup', mt.x+mt.w/2, mt.y+mt.h/2, {on:node});
      check('点编组成员 = 选中整组', E.getSel().length===12, 'sel='+E.getSel().length);
      fire('dblclick', mt.x+mt.w/2, mt.y+mt.h/2, {on:node});
      check('双击进入编组只选单个', E.insideGroup()===gid0 && E.getSel().length===1, 'inside='+E.insideGroup()+' sel='+E.getSel().length);
      window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
      check('Esc 退出编组回到整组', E.insideGroup()===null && E.getSel().length===12, 'inside='+E.insideGroup()+' sel='+E.getSel().length);

      // 16) 解组
      E.ungroupSelection();
      check('解组后组成员清空', sc().elements.filter(function(e){ return e.group===gid0; }).length===0);

      // 17) 围合成院：四面封闭 → 院墙 + 天井，不开门
      E.setTool('house'); drag(600,1250,800,1280);
      E.setTool('house'); drag(600,1350,800,1380);
      E.setTool('house'); drag(600,1280,630,1350);
      E.setTool('house'); drag(770,1280,800,1350);
      var ring=sc().elements.slice(-4), nB=count();
      E.setSel(ring.map(function(e){ return e.id; }));
      E.encloseSelection();
      var wall=sc().elements.filter(function(e){ return e.type==='poly' && e.kind==='yard' && e.group && ring.every(function(r){ return r.group===e.group; }); })[0];
      var court=sc().elements.filter(function(e){ return e.type==='poly' && e.kind==='court' && e.group===(wall||{}).group; })[0];
      check('围合生成院墙', !!wall);
      var cb=court? boxOf(court) : null;
      check('围合自动求天井', !!cb && cb.w*cb.h>=200, cb? Math.round(cb.w)+'x'+Math.round(cb.h) : 'none');
      check('天井不与房屋重叠', !!cb && !ring.some(function(r){ return overlap(cb, boxOf(r)); }));
      check('四面封闭不开大门', !!wall && wall.gate==='', wall? 'gate='+wall.gate : '');
      check('围合新增 2 个图元', count()===nB+2, 'count='+count()+' before='+nB);

      // 18) 围合成院：南面敞开 → 南侧开门，不生成天井
      E.setTool('house'); drag(600,1050,800,1080);
      E.setTool('house'); drag(600,1080,630,1150);
      E.setTool('house'); drag(770,1080,800,1150);
      var u3=sc().elements.slice(-3);
      E.setSel(u3.map(function(e){ return e.id; }));
      E.encloseSelection();
      var wall2=sc().elements.filter(function(e){ return e.type==='poly' && e.kind==='yard' && e.group && u3.every(function(r){ return r.group===e.group; }); })[0];
      var court2=sc().elements.filter(function(e){ return e.type==='poly' && e.kind==='court' && e.group===(wall2||{}).group; });
      check('敞口合院在南侧开门', !!wall2 && wall2.gate==='S', wall2? 'gate='+wall2.gate+' pos='+wall2.gatePos : 'none');
      check('敞口合院不生成天井', court2.length===0, 'courts='+court2.length);

      // 19) 编组 / 副本不与原组串
      E.setSel(u3.map(function(e){ return e.id; }));
      E.groupSelection();
      var g2=u3[0].group;
      check('编组生效', !!g2 && u3.every(function(e){ return e.group===g2; }));
      E.setSel(u3.map(function(e){ return e.id; }));
      document.querySelector('[data-act="dup"]').click();
      var copies=sc().elements.slice(-3);
      check('副本自成一组', copies.every(function(e){ return e.group && e.group!==g2; }), 'new='+copies[0].group+' old='+g2);

      // 20) 屋内名称
      var lbl=find(function(e){ return e.type==='house' && e.label==='门厅'; });
      E.setSel([lbl.id]);
      check('属性面板有屋内名称', !!document.querySelector('#props [data-key="label"]'));
      check('屋内名称进入导出 SVG', E.standaloneSVG().indexOf('门厅')>=0);
      check('全程无脚本错误', document.getElementById('err').style.display!=='block', document.getElementById('err').textContent);

      // 21) 拖拽画布手柄改画布大小
      E.setSel([]);
      var chs=document.querySelectorAll('#overlay [data-ch]');
      check('画布有 3 个拖拽手柄', chs.length===3, 'n='+chs.length);
      var cw0=sc().w, chh0=sc().h;
      var se=document.querySelector('#overlay [data-ch="se"]');
      var cc=toClient(cw0,chh0);
      se.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:cc.x,clientY:cc.y,button:0}));
      fire('mousemove',cw0+200,chh0+100);
      fire('mouseup',cw0+200,chh0+100);
      check('拖右下角手柄画布变大', Math.abs(sc().w-(cw0+200))<11 && Math.abs(sc().h-(chh0+100))<11, sc().w+'x'+sc().h);
      check('宽高输入框同步', document.getElementById('scW').value===String(sc().w) && document.getElementById('scH').value===String(sc().h),
        document.getElementById('scW').value+'/'+document.getElementById('scH').value);
      check('导出 SVG 用新尺寸', E.standaloneSVG().indexOf('viewBox="0 0 '+sc().w+' '+sc().h+'"')>=0);
      check('手柄不进导出 SVG', E.standaloneSVG().indexOf('data-ch')<0);
      document.querySelector('[data-top="undo"]').click();
      check('撤销恢复画布尺寸', sc().w===cw0 && sc().h===chh0, sc().w+'x'+sc().h);
      var se2=document.querySelector('#overlay [data-ch="e"]');
      var c2=toClient(cw0,chh0/2);
      se2.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:c2.x,clientY:c2.y,button:0}));
      fire('mousemove',cw0-300,chh0/2); fire('mouseup',cw0-300,chh0/2);
      check('拖右边手柄只改宽', sc().h===chh0 && sc().w===cw0-300, sc().w+'x'+sc().h);
      document.querySelector('[data-top="undo"]').click();

      // 22) 道路图层：命中层与路面同 z（所见即所得）+ Alt 穿透选中
      E.setSel([]);
      var cpR=find(function(e){ return e.type==='house'; });
      var roads0=sc().elements.filter(function(e){ return e.type==='road'; });
      var lastRoadIdx=sc().elements.indexOf(roads0[roads0.length-1]);
      var ry=cpR.y+cpR.h/2;
      E.setTool('road');
      fire('mousedown',cpR.x-60,ry); fire('mouseup',cpR.x-60,ry);
      fire('mousedown',cpR.x+cpR.w+60,ry); fire('mouseup',cpR.x+cpR.w+60,ry);
      fire('dblclick',cpR.x+cpR.w+60,ry);
      var nr=sc().elements.filter(function(e){ return e.type==='road'; }).slice(-1)[0];
      check('新路插进道路层而不是最顶层', sc().elements.indexOf(nr)===lastRoadIdx+1, 'idx='+sc().elements.indexOf(nr)+' 期望='+(lastRoadIdx+1));
      E.setTool('select');
      var mid=[(nr.pts[0][0]+nr.pts[1][0])/2,(nr.pts[0][1]+nr.pts[1][1])/2];
      fire('mousedown',mid[0],mid[1]); fire('mouseup',mid[0],mid[1]);
      var s1=E.getSel(), e1=sc().elements.filter(function(e){ return s1.indexOf(e.id)>=0; })[0];
      check('路被房屋盖住处也能点中路', !!e1 && e1.id===nr.id, e1? (e1.type+' '+(e1.name||'')) : 'null');
      var cA=toClient(mid[0],mid[1]), topEl=document.elementFromPoint(cA.x,cA.y);
      topEl.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,cancelable:true,clientX:cA.x,clientY:cA.y,button:0,altKey:true}));
      topEl.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,cancelable:true,clientX:cA.x,clientY:cA.y,button:0,altKey:true}));
      var s2=E.getSel(), e2b=sc().elements.filter(function(e){ return s2.indexOf(e.id)>=0; })[0];
      check('Alt+点击穿透选中压在路上的房屋', !!e2b && e2b.type==='house', e2b? (e2b.type+' '+(e2b.name||'')) : 'null');
      var vis=[nr.pts[0][0]+20, nr.pts[0][1]];
      fire('mousedown',vis[0],vis[1]); fire('mouseup',vis[0],vis[1]);
      var s3=E.getSel(), e3=sc().elements.filter(function(e){ return s3.indexOf(e.id)>=0; })[0];
      check('路露出来的部分能直接点中', !!e3 && e3.id===nr.id, e3? (e3.type+' '+(e3.name||'')) : 'null');
      var cap=[nr.pts[0][0]-4, nr.pts[0][1]];
      fire('mousedown',cap[0],cap[1]); fire('mouseup',cap[0],cap[1]);
      var s4=E.getSel(), e4=sc().elements.filter(function(e){ return s4.indexOf(e.id)>=0; })[0];
      check('路端圆头也能点中', !!e4 && e4.id===nr.id, e4? (e4.type+' '+(e4.name||'')) : 'null');

      // 23) id 唯一性：刷新页面后 uid 不推进，新图元不能拿到已存在的 id
      var probe=sc().elements[0], probeId=probe.id;
      probe.id='u1000';
      E.setTool('house'); drag(700,1400,760,1430);
      var nh2=sc().elements.filter(function(e){ return e.type==='house'; }).slice(-1)[0];
      check('场景里已有 u1000 时新图元不会重复拿 u1000', nh2.id!=='u1000', 'new='+nh2.id);
      probe.id=probeId;
      var ids=sc().elements.map(function(e){ return e.id; }), seen={}, dup=0;
      ids.forEach(function(i){ if(seen[i]) dup++; seen[i]=1; });
      check('全场景图元 id 无重复', dup===0, 'dup='+dup);
      var clone=JSON.parse(JSON.stringify(E.getScene()));
      clone.elements.push(JSON.parse(JSON.stringify(clone.elements[0])));
      E.setScene(clone);
      var ids2=E.getScene().elements.map(function(e){ return e.id; }), seen2={}, dup2=0;
      ids2.forEach(function(i){ if(seen2[i]) dup2++; seen2[i]=1; });
      check('导入含重复 id 的场景会自动修复', dup2===0, 'dup='+dup2);

      // 24) 框选：必须完全覆盖才选中；Shift/Ctrl 框选 = 叠加
      E.setTool('house'); drag(900,1050,960,1090);
      var mA=sc().elements.slice(-1)[0];
      E.setTool('house'); drag(900,1120,960,1160);
      var mB=sc().elements.slice(-1)[0];
      E.setTool('select');
      function marquee(x0,y0,x1,y1,opt){ fire('mousedown',x0,y0,{on:svg,ctrl:opt&&opt.ctrl,shift:opt&&opt.shift});
        fire('mousemove',(x0+x1)/2,(y0+y1)/2); fire('mousemove',x1,y1); fire('mouseup',x1,y1); }
      E.setSel([]);
      marquee(mA.x+8,mA.y+8,mA.x+mA.w-8,mA.y+mA.h-8);          // 只框住中间一块
      check('框选只覆盖一部分 = 不选中', E.getSel().indexOf(mA.id)<0, 'sel='+E.getSel().join(','));
      marquee(mA.x-10,mA.y-10,mA.x+mA.w+10,mA.y+mA.h+10);        // 整个框住
      check('框选完全覆盖 = 选中', E.getSel().indexOf(mA.id)>=0, 'sel='+E.getSel().join(','));
      marquee(mA.x-10,mA.y-10,mA.x+mA.w-6,mA.y+mA.h+10);         // 右边差 6px
      check('框选差 6px 没盖全 = 不选中', E.getSel().indexOf(mA.id)<0, 'sel='+E.getSel().join(','));

      // 25) Ctrl+点击 = 增量多选（再点一次取消）
      var nA=document.querySelector('#scene g[data-id="'+mA.id+'"]'), nB=document.querySelector('#scene g[data-id="'+mB.id+'"]');
      function click(x,y,node,opt){ fire('mousedown',x,y,{on:node,ctrl:opt&&opt.ctrl,shift:opt&&opt.shift}); fire('mouseup',x,y,{on:node}); }
      E.setSel([]);
      click(mA.x+20,mA.y+20,nA);
      check('普通点击只选一个', E.getSel().length===1 && E.getSel()[0]===mA.id, 'sel='+E.getSel().join(','));
      click(mB.x+20,mB.y+20,nB,{ctrl:true});
      check('Ctrl+点击另一个 = 增量多选', E.getSel().length===2 && E.getSel().indexOf(mB.id)>=0, 'sel='+E.getSel().join(','));
      click(mB.x+20,mB.y+20,nB,{ctrl:true});
      check('Ctrl 再点一次 = 取消该项', E.getSel().length===1 && E.getSel()[0]===mA.id, 'sel='+E.getSel().join(','));
      click(mB.x+20,mB.y+20,nB,{ctrl:true});
      marquee(mB.x-10,mB.y-10,mB.x+mB.w+10,mB.y+mB.h+10,{ctrl:true});
      check('Ctrl+框选 = 叠加到已选', E.getSel().length===2 && E.getSel().indexOf(mA.id)>=0 && E.getSel().indexOf(mB.id)>=0, 'sel='+E.getSel().join(','));
      E.setSel([]);
      marquee(mB.x-10,mB.y-10,mB.x+mB.w+10,mB.y+mB.h+10);
      check('不带修饰键框选 = 替换已选', E.getSel().length===1 && E.getSel()[0]===mB.id, 'sel='+E.getSel().join(','));
      check('选择工具提示已更新', document.getElementById('hint').textContent.indexOf('Ctrl+点击增量多选')>=0);
    }catch(err){ bad++; log('EXCEPTION '+err.message+' @ '+(err.stack||'').split('\n')[1]); }

    writeLog();
    // 13) PNG 导出管线：SVG → Blob → Image → Canvas，验证画布未被污染
    try{
      var blob=new Blob([E.standaloneSVG()],{type:'image/svg+xml;charset=utf-8'}), url=URL.createObjectURL(blob), im=new Image();
      im.onload=function(){
        try{ var c=document.createElement('canvas'); c.width=300; c.height=300; var g=c.getContext('2d'); g.drawImage(im,0,0,300,300);
          var px=g.getImageData(150,150,1,1).data;
          check('PNG 导出管线可用（画布未污染）', px.length===4, 'rgba='+[px[0],px[1],px[2],px[3]].join(','));
        }catch(e2){ check('PNG 导出管线可用（画布未污染）', false, e2.message); }
        URL.revokeObjectURL(url); writeLog();
      };
      im.onerror=function(){ check('SVG 可作为图片载入', false); URL.revokeObjectURL(url); writeLog(); };
      im.src=url;
    }catch(e3){ check('PNG 导出管线可用', false, e3.message); writeLog(); }

    function writeLog(){ log('---- 通过 '+ok+' / 失败 '+bad);
      document.getElementById('selftest').textContent=out.join('\n'); document.title='selftest done'; }
  }, 400);
});
</script>
"""

marker = "</body>"
assert marker in src
io.open("_selftest.html", "w", encoding="utf-8").write(src.replace(marker, TEST + marker))
print("_selftest.html written")

"""Self-contained HTML treemap report (no external assets)."""
from __future__ import annotations

import html as _html
import json

from .core import human

_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>whybig — __TARGET__</title>
<style>
:root { --bg:#0f1115; --fg:#e6e6e6; --dim:#8b93a3; --card:#181b22; --line:#2a2f3a; }
@media (prefers-color-scheme: light) {
  :root { --bg:#f6f7f9; --fg:#1a1d23; --dim:#5b6472; --card:#ffffff; --line:#dde1e8; }
}
* { box-sizing:border-box; margin:0; }
body { background:var(--bg); color:var(--fg);
       font:14px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace; padding:24px; }
h1 { font-size:18px; margin-bottom:2px; }
.sub { color:var(--dim); margin-bottom:16px; }
#crumb { margin-bottom:8px; color:var(--dim); min-height:1.5em; }
#crumb a { color:#6aa9ff; cursor:pointer; text-decoration:none; }
#map { position:relative; width:100%; height:520px; border:1px solid var(--line);
       border-radius:8px; overflow:hidden; background:var(--card); }
.tile { position:absolute; overflow:hidden; border:1px solid var(--bg); border-radius:3px;
        padding:4px 6px; font-size:12px; cursor:default; }
.tile.zoomable { cursor:pointer; }
.tile:hover { filter:brightness(1.18); }
.tile .sz { color:rgba(255,255,255,.75); font-size:11px; }
.findings { margin-top:24px; }
.finding { background:var(--card); border:1px solid var(--line); border-radius:8px;
           padding:12px 16px; margin-bottom:10px; }
.finding .head { display:flex; gap:12px; align-items:baseline; }
.finding .rule { color:#6aa9ff; }
.finding .size { font-weight:bold; }
.finding .fix { color:var(--dim); margin-top:4px; }
.finding .fix b { color:#7ee787; font-weight:normal; }
</style>
</head>
<body>
<h1>why is this so big?</h1>
<div class="sub">__TARGET__ &middot; __KIND__ &middot; __TOTAL__</div>
<div id="crumb"></div>
<div id="map"></div>
<div class="findings">__FINDINGS__</div>
<script>
const DATA = __DATA__;
const map = document.getElementById('map');
const crumb = document.getElementById('crumb');
let stack = [DATA];

function fmt(n){
  const u=['B','KB','MB','GB','TB']; let i=0;
  while(n>=1024 && i<u.length-1){ n/=1024; i++; }
  return (i? n.toFixed(1): n) + ' ' + u[i];
}
function hue(name){
  let h=0; for(const c of name) h=(h*31+c.charCodeAt(0))>>>0;
  return h%360;
}
// squarified treemap
function squarify(items,x,y,w,h,out){
  items=items.filter(it=>it.size>0);
  if(!items.length) return;
  const total=items.reduce((a,b)=>a+b.size,0);
  const scale=w*h/total;
  let row=[], rest=items.slice();
  function worst(row,len){
    const s=row.reduce((a,b)=>a+b.size*scale,0);
    let m=0;
    for(const it of row){
      const a=it.size*scale;
      m=Math.max(m,(len*len*a)/(s*s),(s*s)/(len*len*a));
    }
    return m;
  }
  function layoutRow(row){
    const s=row.reduce((a,b)=>a+b.size*scale,0);
    if(w>=h){
      const rw=s/h; let cy=y;
      for(const it of row){ const rh=it.size*scale/rw; out.push({it,x,y:cy,w:rw,h:rh}); cy+=rh; }
      x+=rw; w-=rw;
    } else {
      const rh=s/w; let cx=x;
      for(const it of row){ const rw2=it.size*scale/rh; out.push({it,x:cx,y,w:rw2,h:rh}); cx+=rw2; }
      y+=rh; h-=rh;
    }
  }
  while(rest.length){
    const it=rest[0], len=Math.min(w,h);
    if(!row.length || worst(row.concat([it]),len)<=worst(row,len)){
      row.push(it); rest.shift();
    } else { layoutRow(row); row=[]; }
  }
  if(row.length) layoutRow(row);
}
function render(){
  const node=stack[stack.length-1];
  crumb.innerHTML=stack.map((n,i)=>
    i===stack.length-1
      ? `<b>${n.name}</b>`
      : `<a data-i="${i}">${n.name}</a>`
  ).join(' &#8250; ');
  crumb.querySelectorAll('a').forEach(a=>a.onclick=()=>{
    stack=stack.slice(0,+a.dataset.i+1); render();
  });
  map.innerHTML='';
  const kids=(node.children||[]).slice().sort((a,b)=>b.size-a.size);
  const W=map.clientWidth, H=map.clientHeight, out=[];
  squarify(kids,0,0,W,H,out);
  for(const r of out){
    const d=document.createElement('div');
    d.className='tile'+(r.it.children&&r.it.children.length?' zoomable':'');
    d.style.left=r.x+'px'; d.style.top=r.y+'px';
    d.style.width=Math.max(r.w-1,0)+'px'; d.style.height=Math.max(r.h-1,0)+'px';
    const hh=hue(r.it.name);
    d.style.background=`hsl(${hh} 45% 34%)`;
    d.title=`${r.it.name} — ${fmt(r.it.size)}`;
    if(r.w>50 && r.h>24)
      d.innerHTML=`<div>${r.it.name}</div><div class="sz">${fmt(r.it.size)}</div>`;
    if(r.it.children&&r.it.children.length)
      d.onclick=()=>{ stack.push(r.it); render(); };
    map.appendChild(d);
  }
}
window.addEventListener('resize',render);
render();
</script>
</body>
</html>
"""


def render_html(report):
    findings_html = []
    for f in report.findings:
        findings_html.append(
            '<div class="finding"><div class="head">'
            f'<span class="rule">[{_html.escape(f.rule)}]</span>'
            f'<span class="size">{human(f.size)}</span>'
            f'<span>{_html.escape(f.title)}</span></div>'
            f'<div>{_html.escape(f.message)}</div>'
            f'<div class="fix">fix: <b>{_html.escape(f.fix)}</b></div></div>'
        )
    if not findings_html:
        findings_html.append('<div class="finding">No findings — explore the treemap.</div>')
    page = (
        _TEMPLATE
        .replace("__TARGET__", _html.escape(report.target))
        .replace("__KIND__", _html.escape(report.kind))
        .replace("__TOTAL__", human(report.total))
        .replace("__FINDINGS__", "\n".join(findings_html))
        .replace("__DATA__", json.dumps(report.tree.to_dict(), separators=(",", ":")))
    )
    return page

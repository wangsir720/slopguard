# -*- coding: utf-8 -*-
"""构建 slopguard 浏览器在线体验页（单文件自包含，判定内核 1:1 复刻自 slopguard.py）。

规则包、示例文本直接读取真实文件注入，零手抄误差。
输出：
  - site/slopguard-playground.html
  - dist/slopguard-在线体验.html
"""
import json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = r"C:\Users\wanglibin\WorkBuddy\内推码\求职\06-作品集\site"
DIST = os.path.join(HERE, "dist")

pack = json.load(open(os.path.join(HERE, "rules", "b2b-resume.json"), encoding="utf-8"))
before = open(os.path.join(HERE, "examples", "before.txt"), encoding="utf-8").read().strip()
after = open(os.path.join(HERE, "examples", "after.txt"), encoding="utf-8").read().strip()
story = open(os.path.join(HERE, "STORY.md"), encoding="utf-8").read().strip()

TPL = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>slopguard 在线体验 · 中文 B 端对外文案发前门禁 | 王立斌 @wangsir720</title>
<meta name="description" content="把中文文案粘贴进来，逐句回指原文位置、命中规则、判定依据、改法与保留边界。判定逻辑与 rules/b2b-resume.json v0.2.0 同源，纯本地运行，不上传文本。">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' fill='%232563EB'/%3E%3Ctext x='32' y='45' font-family='Georgia,serif' font-size='38' fill='%23fff' text-anchor='middle'%3ES%3C/text%3E%3C/svg%3E">
<style>
:root{
  --bg:#f6f8fc;--card:#ffffff;--ink:#1e293b;--muted:#64748b;--line:#e2e8f0;
  --blue:#2563eb;--blue-soft:#eff6ff;--red:#dc2626;--red-soft:#fef2f2;
  --green:#16a34a;--green-soft:#f0fdf4;--amber:#b45309;--amber-soft:#fffbeb;
  --mono:'Cascadia Code',Consolas,monospace;--sans:-apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.7;-webkit-font-smoothing:antialiased}
.wrap{max-width:1000px;margin:0 auto;padding:0 22px}
header{border-bottom:1px solid var(--line);background:var(--card)}
header .wrap{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;padding-top:16px;padding-bottom:16px}
.brand{display:flex;align-items:center;gap:12px}
.brand img{width:44px;height:44px;border-radius:10px;border:1px solid var(--line)}
.brand b{font-size:19px;letter-spacing:.01em;display:block;line-height:1.2}
.brand span{font-size:12px;color:var(--muted)}
.top a{color:var(--blue);text-decoration:none;font-size:13px;border-bottom:1px solid #bfdbfe;margin-left:14px}
.top a:hover{color:var(--red);border-color:#fecaca}
main{padding:30px 0 60px}
.hero h1{font-size:27px;line-height:1.35;margin:0 0 8px;letter-spacing:.01em}
.hero p{margin:0 0 20px;color:var(--muted);font-size:14.5px;max-width:60em}
.badge-row{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:22px}
.badge{font-size:12px;padding:4px 11px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--muted)}
.badge.b{background:var(--blue-soft);border-color:#bfdbfe;color:var(--blue)}
.panel{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px 22px;margin-bottom:20px}
.panel-h{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:12px}
.panel-h h2{font-size:15px;margin:0;font-weight:600;display:flex;align-items:center;gap:9px}
.panel-h h2 em{font-style:normal;font-family:var(--mono);font-size:11px;color:var(--blue);background:var(--blue-soft);padding:2px 8px;border-radius:4px}
.samples{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.samples button, .go, .mini{font-family:inherit;font-size:12.5px;padding:6px 13px;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:6px;cursor:pointer}
.samples button:hover,.mini:hover{border-color:var(--blue);color:var(--blue)}
textarea{width:100%;min-height:150px;border:1px solid var(--line);border-radius:8px;background:#fff;padding:13px 15px;font-family:var(--sans);font-size:14.5px;line-height:1.75;color:var(--ink);resize:vertical}
textarea:focus{outline:none;border-color:var(--blue);box-shadow:0 0 0 3px rgba(37,99,235,.1)}
.bar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:12px}
.opts{display:flex;align-items:center;gap:14px;flex-wrap:wrap;font-size:12.5px;color:var(--muted)}
.opts label{display:flex;align-items:center;gap:6px;cursor:pointer}
.go{background:var(--blue);color:#fff;border-color:var(--blue);font-size:14px;padding:9px 24px;font-weight:500}
.go:hover{background:#1d4ed8;border-color:#1d4ed8;color:#fff}
.go:disabled{opacity:.6;cursor:default}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--line);border:1px solid var(--line);border-radius:10px;overflow:hidden;margin-bottom:18px}
.kpi{background:var(--card);padding:15px 16px}
.kpi .n{font-size:27px;font-weight:600;line-height:1.2}
.kpi .l{font-size:12px;color:var(--muted);margin-top:2px}
.kpi.pass .n{color:var(--green)} .kpi.fail .n{color:var(--red)} .kpi.review .n{color:var(--amber)}
.verdict-box{border-radius:10px;padding:14px 18px;margin-bottom:18px;border:1px solid var(--line);background:var(--card);font-size:14px}
.verdict-box.pass{background:var(--green-soft);border-color:#bbf7d0} .verdict-box.fail{background:var(--red-soft);border-color:#fecaca} .verdict-box.review{background:var(--amber-soft);border-color:#fde68a}
.verdict-box b{font-size:15px}
.dims{display:grid;grid-template-columns:repeat(7,1fr);gap:8px;margin-bottom:20px}
.dim{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:9px 10px;text-align:center}
.dim b{display:block;font-family:var(--mono);font-size:16px;color:var(--blue)}
.dim span{font-size:10.5px;color:var(--muted);line-height:1.3;display:block;margin-top:2px}
.dim.hit{border-color:#fecaca;background:var(--red-soft)}
.dim.hit b{color:var(--red)}
.h2{font-size:15px;margin:22px 0 12px;font-weight:600;display:flex;align-items:center;gap:9px}
.cite{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--blue);border-radius:8px;padding:13px 16px;margin-bottom:11px}
.cite.sev3{border-left-color:var(--red)} .cite.sev2{border-left-color:var(--amber)}
.cite-h{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:8px}
.cite-h .rid{font-family:var(--mono);font-size:12px;color:var(--blue);font-weight:600}
.cite-h .meta{font-family:var(--mono);font-size:11px;color:var(--muted)}
.cite .row{font-size:13.5px;margin:3px 0}
.cite .k{color:var(--muted);font-weight:600;margin-right:6px}
mark{background:#fef08a;color:#7c2d12;padding:0 2px;border-radius:2px}
.mark-src{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 14px;font-size:13.5px;line-height:1.9;white-space:pre-wrap;overflow-wrap:anywhere;margin-bottom:14px}
.rewrite{background:var(--blue-soft);border:1px solid #bfdbfe;border-radius:8px;padding:13px 16px;font-size:13.5px;margin-top:10px}
.rewrite pre{margin:8px 0 0;white-space:pre-wrap;font-family:var(--sans);font-size:13.5px}
.note{font-size:12.5px;color:var(--muted)}
.code{background:#0f172a;color:#e2e8f0;border-radius:8px;padding:12px 15px;font-family:var(--mono);font-size:12.5px;overflow-x:auto;line-height:1.7}
.code .c{color:#94a3b8}
footer{border-top:1px solid var(--line);color:var(--muted);font-size:12.5px;padding:22px 0 40px}
footer a{color:var(--blue);text-decoration:none}
footer a:hover{color:var(--red)}
.empty{color:var(--muted);font-size:13.5px}
@media(max-width:720px){.kpis{grid-template-columns:repeat(2,1fr)}.dims{grid-template-columns:repeat(4,1fr)}.hero h1{font-size:22px}}
@media print{header .top, .samples, .go, .opts{display:none}body{background:#fff}textarea{border:0}}
</style>
</head>
<body>
<header><div class="wrap">
  <div class="brand">
    <img src="__LOGO__" alt="slopguard Logo">
    <div><b>slopguard</b><span>中文 B 端对外文案发前门禁 · 王立斌 @wangsir720</span></div>
  </div>
  <div class="top"><a href="work/slopguard.html">完整案例</a><a href="https://github.com/wangsir720/slopguard" target="_blank" rel="noopener">GitHub</a><a href="https://gitee.com/binliwang/slopguard" target="_blank" rel="noopener">Gitee</a></div>
</div></header>

<main class="wrap">
<section class="hero">
  <h1>不替你重写，只逐句指出哪里会穿帮</h1>
  <p>把简历、方案、售前材料或客户邮件粘贴进来，逐句回指原文位置、命中规则、判定依据、改法与保留边界。判定逻辑与规则包 <code>rules/b2b-resume.json</code> v0.2.0 同源，纯本地浏览器运行，文本不上传。</p>
  <div class="badge-row">
    <span class="badge b">确定性规则 · 零第三方依赖</span>
    <span class="badge">10 条规则 / 7 维度</span>
    <span class="badge">只判形式与套话 · 语义不打分</span>
    <span class="badge">改不动转人工 · 不承诺收益</span>
  </div>
</section>

<section class="panel">
  <div class="panel-h">
    <h2><em>INPUT</em> 粘贴待检文案</h2>
    <div class="samples">
      <button type="button" data-sample="before">典型 AI 味（0 分 / 8 条 / 28 处）</button>
      <button type="button" data-sample="after">名词化陈述（100 分 / 0 命中）</button>
      <button type="button" data-sample="story">STORY.md 自证文本</button>
    </div>
  </div>
  <textarea id="txt" placeholder="粘贴中文 B 端对外文案（简历 / 方案 / 售前材料 / 客户邮件）……"></textarea>
  <div class="bar">
    <div class="opts">
      <span id="chars">0 字（上限 8000）</span>
      <label><input type="checkbox" id="allowPerson"> 豁免第一人称（--allow-person）</label>
    </div>
    <button type="button" class="go" id="run">开始体检 →</button>
  </div>
</section>

<div id="out"></div>

<section class="panel">
  <div class="panel-h"><h2><em>CLI</em> 同一内核的命令行用法</h2></div>
  <div class="code"><span class="c"># Skill 一键安装</span>
npx skills add wangsir720/slopguard

<span class="c"># CLI 发前体检</span>
python slopguard.py check your_copy.txt

<span class="c"># 回归门（防规则 / 文案回退）</span>
python slopguard.py regress examples/baseline.json examples/</div>
  <p class="note" style="margin:12px 0 0">本页为 CLI 内核的浏览器体验版，判定结果与 <code>python slopguard.py check</code> 同源；完整回归门与规则包见仓库。</p>
</section>
</main>

<footer><div class="wrap">
  数据口径：规则包 <code>__PACK__</code> v__VERSION__；判定仅覆盖形式与套话，语义不打分，无法确定性改写时转人工。署名：王立斌 @wangsir720 ·
  <a href="https://github.com/wangsir720/slopguard" target="_blank" rel="noopener">github.com/wangsir720/slopguard</a> ·
  <a href="https://gitee.com/binliwang/slopguard" target="_blank" rel="noopener">gitee.com/binliwang/slopguard</a>
</div></footer>

<script>
/* === 判定内核：1:1 复刻自 slopguard.py，规则包由真实文件注入 === */
var PACK = __PACK_JSON__;
var SAMPLES = __SAMPLES_JSON__;

function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
function charLen(s){return Array.from(s).length;}

function _spans(text, rule){
  var out=[];
  if(rule.regex){
    var re=new RegExp(rule.regex,'g'), m;
    while((m=re.exec(text))!==null){
      out.push([m[0], m.index, out.length]);
      if(m[0].length===0) re.lastIndex++;
    }
  }
  (rule.words||[]).forEach(function(w){
    var start=0,i;
    while((i=text.indexOf(w,start))>=0){
      out.push([w,i,out.length]);
      start=i+w.length;
    }
  });
  out.sort(function(a,b){return a[1]-b[1] || a[2]-b[2];});
  var merged=[];
  out.forEach(function(it){
    var span=it[0], pos=it[1];
    if(merged.length && pos < merged[merged.length-1][1]){
      if(span.length > merged[merged.length-1][0].length){
        merged[merged.length-1]=[span,pos,pos+span.length];
      }
      return;
    }
    merged.push([span,pos,pos+span.length]);
  });
  return merged.map(function(x){return [x[0],x[1]];});
}

function _clean_punct(t){
  t=t.replace(/^[，,、\s]+/,'');
  t=t.replace(/[，,]{2,}/g,'，');
  t=t.replace(/[，,](?=[。！？；.!?;]|$)/g,'');
  return t.trim();
}

function _auto_fix(text, rules_hit){
  var t=text, changed=false;
  rules_hit.forEach(function(rule){
    (rule.auto_fix||[]).forEach(function(pair){
      if(t.indexOf(pair[0])>=0){ t=t.split(pair[0]).join(pair[1]); changed=true; }
    });
  });
  if(changed) t=_clean_punct(t);
  return changed ? [t,true] : [null,false];
}

function _bare_score(text, allow_person){
  var sc=PACK.scoring, score=sc.base;
  PACK.rules.forEach(function(rule){
    if(allow_person && rule.dimension==='person') return;
    if(_spans(text,rule).length) score=Math.max(0, score - sc.deduct[String(rule.severity)]);
  });
  return score;
}

function check(text, allow_person){
  text=(text||'').trim();
  if(!text) return {error:'文本不能为空'};
  if(charLen(text)>8000) return {error:'文本过长（上限 8000 字）'};
  var sc=PACK.scoring, score=sc.base, hits=[], dims={}, applied=[];
  PACK.dimensions.forEach(function(d){dims[d[0]]=0;});
  PACK.rules.forEach(function(rule){
    if(allow_person && rule.dimension==='person') return;
    var spans=_spans(text,rule);
    if(!spans.length) return;
    var deduct=sc.deduct[String(rule.severity)];
    score=Math.max(0, score-deduct);
    dims[rule.dimension]+=1;
    hits.push({
      rule_id:rule.id, title:rule.title, dimension:rule.dimension,
      severity:rule.severity,
      spans:spans.map(function(s){return s[0];}),
      pos:spans.map(function(s){return s[1];}),
      why:rule.why, fix:rule.fix, keep:rule.keep||'', deduct:deduct
    });
    applied.push(rule);
  });
  hits.sort(function(a,b){return (b.severity-a.severity) || (a.pos[0]-b.pos[0]);});
  var verdict = score>=sc.verdict.pass ? 'pass' : (score>=sc.verdict.review ? 'review' : 'fail');
  var label = {pass:'放行', review:'待复核', fail:'拦截'}[verdict];
  var rewrite=null, rw_changed=false, rw_score=null, rw_note='';
  if(hits.length){
    var fix=_auto_fix(text,applied), cand=fix[0], ok=fix[1];
    if(ok && cand && cand!==text){
      rewrite=cand; rw_changed=true; rw_score=_bare_score(cand,allow_person);
      rw_note = rw_score<=score ? '确定性替换未提分，建议按 fix 人工改写' : '确定性替换（可提分）';
    } else {
      rw_note='命中需人工改写项，确定性替换无法保证准确';
    }
  } else {
    rw_note='未命中 AI 味规则';
  }
  return {
    score:score, verdict:verdict, label:label,
    hit_count:hits.reduce(function(a,h){return a+h.spans.length;},0),
    rule_count:hits.length, hits:hits, dims:dims,
    rewrite:rewrite, rewrite_changed:rw_changed, rewrite_score:rw_score, rewrite_note:rw_note,
    chars:charLen(text), pack:PACK.pack, pack_version:PACK.version
  };
}

/* === 渲染 === */
var DIM_NAME={};
PACK.dimensions.forEach(function(d){DIM_NAME[d[0]]=d[1];});

function highlight(text, r){
  var pts=[];
  r.hits.forEach(function(h){
    h.pos.forEach(function(p,i){pts.push([p,p+h.spans[i].length]);});
  });
  pts.sort(function(a,b){return a[0]-b[0];});
  var arr=Array.from(text), html='', last=0;
  pts.forEach(function(p){
    if(p[0]<last) return;
    html+=esc(arr.slice(last,p[0]).join(''));
    html+='<mark>'+esc(arr.slice(p[0],p[1]).join(''))+'</mark>';
    last=p[1];
  });
  html+=esc(arr.slice(last).join(''));
  return html;
}

function render(r){
  var box=document.getElementById('out');
  if(r.error){box.innerHTML='<div class="verdict-box fail"><b>'+esc(r.error)+'</b></div>';return;}
  var h='';
  h+='<div class="kpis">';
  h+='<div class="kpi '+r.verdict+'"><div class="n">'+r.score+' 分</div><div class="l">'+r.label+' · '+r.verdict+'</div></div>';
  h+='<div class="kpi"><div class="n">'+r.hit_count+' 处</div><div class="l">命中位置</div></div>';
  h+='<div class="kpi"><div class="n">'+r.rule_count+' 条</div><div class="l">命中规则</div></div>';
  h+='<div class="kpi"><div class="n">'+r.chars+' 字</div><div class="l">文本长度</div></div>';
  h+='</div>';
  h+='<div class="verdict-box '+r.verdict+'"><b>'+(r.verdict==='pass'?'放行':(r.verdict==='review'?'待复核':'拦截'))+'</b> · '+esc(r.rewrite_note)+'</div>';
  h+='<div class="dims">';
  PACK.dimensions.forEach(function(d){
    var n=r.dims[d[0]]||0;
    h+='<div class="dim'+(n>0?' hit':'')+'"><b>'+n+'</b><span>'+esc(d[1])+'</span></div>';
  });
  h+='</div>';
  if(r.hits.length){
    h+='<div class="h2">原文命中标注</div><div class="mark-src">'+highlight(document.getElementById('txt').value, r)+'</div>';
    h+='<div class="h2">逐句回指 · 依据 · 改法 · 保留边界</div>';
    r.hits.forEach(function(x){
      h+='<div class="cite sev'+x.severity+'">';
      h+='<div class="cite-h"><span class="rid">['+esc(x.rule_id)+'] '+esc(x.title)+'</span><span class="meta">严重度 '+x.severity+' · -'+x.deduct+' · 命中 '+x.spans.length+' 处</span></div>';
      h+='<div class="row"><span class="k">回指</span>'+x.spans.map(function(s){return '「'+esc(s)+'」';}).join(' / ')+'</div>';
      h+='<div class="row"><span class="k">依据</span>'+esc(x.why)+'</div>';
      h+='<div class="row"><span class="k">改法</span>'+esc(x.fix)+'</div>';
      if(x.keep) h+='<div class="row"><span class="k">保留边界</span>'+esc(x.keep)+'</div>';
      h+='</div>';
    });
  } else {
    h+='<div class="verdict-box pass"><b>未命中 AI 味规则</b> · 文本通过发前体检（仅形式与套话层，语义需人工复核）。</div>';
  }
  if(r.rewrite){
    h+='<div class="rewrite"><b>确定性改写建议 → '+r.rewrite_score+' 分</b><pre>'+esc(r.rewrite)+'</pre><div class="note" style="margin-top:8px">'+esc(r.rewrite_note)+'；改写仅供参考，保留边界优先。</div></div>';
  }
  box.innerHTML=h;
}

var txt=document.getElementById('txt');
function syncChars(){document.getElementById('chars').textContent=charLen(txt.value)+' 字（上限 8000）';}
txt.addEventListener('input',syncChars);
document.querySelectorAll('[data-sample]').forEach(function(b){
  b.addEventListener('click',function(){
    txt.value=SAMPLES[b.getAttribute('data-sample')];syncChars();
    render(check(txt.value,document.getElementById('allowPerson').checked));
  });
});
document.getElementById('run').addEventListener('click',function(){
  render(check(txt.value,document.getElementById('allowPerson').checked));
});
document.getElementById('allowPerson').addEventListener('change',function(){
  if(txt.value.trim()) render(check(txt.value,this.checked));
});
txt.value=SAMPLES.before; syncChars(); render(check(txt.value,false));
</script>
</body>
</html>
'''

logo = os.path.join(SITE, "assets", "img", "slopguard-logo.png")
logo_b64 = __import__("base64").b64encode(open(logo, "rb").read()).decode("ascii")
html = (TPL
        .replace("__PACK__", pack["pack"])
        .replace("__VERSION__", pack["version"])
        .replace("__PACK_JSON__", json.dumps(pack, ensure_ascii=False))
        .replace("__SAMPLES_JSON__", json.dumps({"before": before, "after": after, "story": story}, ensure_ascii=False))
        .replace("__LOGO__", "data:image/png;base64," + logo_b64))

p1 = os.path.join(SITE, "slopguard-playground.html")
p2 = os.path.join(DIST, "slopguard-在线体验.html")
open(p1, "w", encoding="utf-8").write(html)
shutil.copyfile(p1, p2)
print("OK", p1, len(html))
print("OK", p2)

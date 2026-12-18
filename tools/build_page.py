#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 30 个 wav 内嵌成一个可离线试听的 HTML 页面。"""
import base64
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOUNDS = os.path.join(ROOT, "sounds")

with open(os.path.join(SOUNDS, "manifest.json"), encoding="utf-8") as f:
    items = json.load(f)

TAG_CLASS = {"完成": "done", "需确认": "ask", "通用": "both"}

cards = []
for it in items:
    with open(os.path.join(SOUNDS, it["file"]), "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    cards.append(f'''      <div class="card" data-tag="{it["tag"]}" data-num="{it["num"]}" data-name="{it["name"]}">
        <button class="play" aria-label="播放 {it["num"]} 号"><span class="num">{it["num"]:02d}</span><span class="ico">▶</span></button>
        <div class="meta">
          <div class="title"><span class="name">{it["name"]}</span><span class="tag {TAG_CLASS[it["tag"]]}">{it["tag"]}</span></div>
          <div class="desc">{it["desc"]}</div>
        </div>
        <audio preload="none" src="data:audio/wav;base64,{b64}"></audio>
      </div>''')

html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI 提示音 · 30 个 1 秒音效试听</title>
<style>
  :root {{
    --bg: #121417; --panel: #1b1e24; --panel2: #22262e; --line: #2c313b;
    --text: #e8eaed; --sub: #9aa1ad; --dim: #6b7280;
    --done: #3ecf8e; --ask: #f5a524; --both: #6ea8fe;
    --accent: #e8eaed;
  }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; background: var(--bg); color: var(--text);
    font-family: -apple-system, "PingFang SC", "Helvetica Neue", sans-serif; -webkit-font-smoothing: antialiased; }}
  .wrap {{ max-width: 980px; margin: 0 auto; padding: 28px 20px 64px; }}
  header {{ display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 14px; margin-bottom: 18px; }}
  h1 {{ font-size: 21px; margin: 0 0 6px; font-weight: 650; letter-spacing: .2px; }}
  .sub {{ color: var(--sub); font-size: 13px; line-height: 1.6; }}
  .sub b {{ color: var(--text); font-weight: 600; }}
  .tools {{ display: flex; gap: 8px; align-items: center; }}
  .btn {{ background: var(--panel2); color: var(--text); border: 1px solid var(--line); border-radius: 8px;
    padding: 8px 14px; font-size: 13px; cursor: pointer; transition: .15s; }}
  .btn:hover {{ border-color: #4a5160; background: #2a2f39; }}
  .btn.active {{ background: var(--text); color: #111; border-color: var(--text); }}
  .filters {{ display: flex; gap: 8px; margin: 16px 0 18px; flex-wrap: wrap; }}
  .chip {{ border: 1px solid var(--line); background: transparent; color: var(--sub); font-size: 12.5px;
    padding: 5px 12px; border-radius: 999px; cursor: pointer; }}
  .chip.on {{ color: var(--text); border-color: #596273; background: var(--panel); }}
  .grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
  @media (max-width: 680px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  .card {{ display: flex; align-items: center; gap: 12px; background: var(--panel); border: 1px solid var(--line);
    border-radius: 12px; padding: 12px 14px 12px 12px; cursor: pointer; transition: border-color .15s, background .15s; }}
  .card:hover {{ background: var(--panel2); border-color: #3a4150; }}
  .card.playing {{ border-color: #8b93a3; background: var(--panel2); }}
  .card.hidden {{ display: none; }}
  .play {{ flex: none; width: 46px; height: 46px; border-radius: 10px; border: 1px solid var(--line);
    background: #16191e; color: var(--text); display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 1px; padding: 0; cursor: pointer; }}
  .play .num {{ font-size: 11px; color: var(--sub); font-variant-numeric: tabular-nums; line-height: 1; }}
  .play .ico {{ font-size: 11px; line-height: 1.2; color: var(--text); }}
  .card.playing .play {{ background: var(--text); border-color: var(--text); }}
  .card.playing .play .num, .card.playing .play .ico {{ color: #13161a; }}
  .meta {{ min-width: 0; }}
  .title {{ display: flex; align-items: center; gap: 8px; }}
  .name {{ font-size: 14.5px; font-weight: 600; }}
  .tag {{ font-size: 11px; padding: 1px 6px; border-radius: 4px; font-weight: 500; letter-spacing: .3px; }}
  .tag.done {{ color: var(--done); background: rgba(62,207,142,.12); }}
  .tag.ask  {{ color: var(--ask);  background: rgba(245,165,36,.12); }}
  .tag.both {{ color: var(--both); background: rgba(110,168,254,.12); }}
  .desc {{ font-size: 12.5px; color: var(--sub); margin-top: 4px; line-height: 1.5; }}
  footer {{ margin-top: 26px; padding-top: 16px; border-top: 1px solid var(--line); color: var(--dim);
    font-size: 12.5px; line-height: 1.8; }}
  footer b {{ color: var(--sub); font-weight: 600; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>AI 提示音 · 30 个 1 秒音效</h1>
      <div class="sub">点卡片试听。听完告诉我编号就行，例如：<b>完成用 3，需确认用 14</b>。<br>标签是设计时的建议用途，可混用。</div>
    </div>
    <div class="tools">
      <button class="btn" id="seqBtn">▶ 连播全部</button>
    </div>
  </header>

  <div class="filters" id="filters">
    <button class="chip on" data-f="all">全部 30</button>
    <button class="chip" data-f="完成">完成 12</button>
    <button class="chip" data-f="需确认">需确认 10</button>
    <button class="chip" data-f="通用">通用 8</button>
  </div>

  <div class="grid" id="grid">
{chr(10).join(cards)}
  </div>

  <footer>
    <b>说明</b>　全部为程序合成的 44.1kHz 立体声 WAV，原文件在 <code>sounds/</code> 目录。任何一条都可以再调：音高、长短（0.5–1.5s）、更亮/更闷、更响/更轻。<br>
    <b>建议</b>　「完成」挑一条柔和不抢戏的，「需确认」挑一条辨识度高、不会和完成搞混的。
  </footer>
</div>

<script>
  const cards = [...document.querySelectorAll('.card')];
  const audios = cards.map(c => c.querySelector('audio'));
  let current = null;        // 正在播放的卡片
  let seq = false;           // 连播模式
  let seqTimer = null;

  function stopAll() {{
    audios.forEach(a => {{ a.pause(); a.currentTime = 0; }});
    cards.forEach(c => c.classList.remove('playing'));
    current = null;
  }}

  function playCard(card) {{
    const a = card.querySelector('audio');
    if (current === card && !a.paused) {{ stopAll(); return; }}
    stopAll();
    current = card;
    card.classList.add('playing');
    a.currentTime = 0;
    a.play().catch(() => {{}});
  }}

  function nextOf(card) {{
    const visible = cards.filter(c => !c.classList.contains('hidden'));
    const i = visible.indexOf(card);
    return visible[(i + 1) % visible.length];
  }}

  cards.forEach(card => {{
    const a = card.querySelector('audio');
    card.addEventListener('click', () => playCard(card));
    a.addEventListener('ended', () => {{
      card.classList.remove('playing');
      if (seq) {{
        seqTimer = setTimeout(() => {{
          if (!seq) return;
          const n = nextOf(card);
          current = null;
          playCard(n);
        }}, 350);
      }} else {{
        current = null;
      }}
    }});
  }});

  document.getElementById('filters').addEventListener('click', e => {{
    const b = e.target.closest('.chip'); if (!b) return;
    document.querySelectorAll('.chip').forEach(x => x.classList.toggle('on', x === b));
    const f = b.dataset.f;
    cards.forEach(c => c.classList.toggle('hidden', f !== 'all' && c.dataset.tag !== f));
  }});

  const seqBtn = document.getElementById('seqBtn');
  seqBtn.addEventListener('click', () => {{
    seq = !seq;
    seqBtn.classList.toggle('active', seq);
    seqBtn.textContent = seq ? '■ 停止连播' : '▶ 连播全部';
    clearTimeout(seqTimer);
    if (seq) {{
      const visible = cards.filter(c => !c.classList.contains('hidden'));
      current = null; playCard(visible[0]);
    }} else {{
      stopAll();
    }}
  }});
</script>
</body>
</html>'''

out = os.path.join(ROOT, "audition.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(html)
print("wrote", out, round(os.path.getsize(out) / 1024 / 1024, 2), "MB")

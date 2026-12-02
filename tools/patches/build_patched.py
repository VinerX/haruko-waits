# -*- coding: utf-8 -*-
import json
import os
import re
import subprocess
import sys

SCRATCH = os.environ.get('HARUKO_WORK_DIR', os.path.dirname(os.path.abspath(__file__)))
SRC_HTML = os.environ.get('HARUKO_SRC_HTML', os.path.abspath(os.path.join(SCRATCH, '..', '..', 'dist', 'Haruko-Zhdet.html')))
OUT_HTML = os.path.join(SCRATCH, 'Haruko-Zhdet-patched.html')

sys.path.insert(0, SCRATCH)
sys.path.insert(0, os.path.join(SCRATCH, 'model_study'))
sys.path.insert(0, os.path.join(SCRATCH, 'hair_fix'))
from translations import EN_EXACT
from voice_en_patch import apply_voice_en_patch, validate_voice_en_dir
from outfit_options import apply_outfit_option
from hair_patch import apply_hair_fix


def replace_once(text: str, old: str, new: str, label: str) -> str:
    cnt = text.count(old)
    if cnt != 1:
        raise RuntimeError(f'Patch [{label}] expected 1 match, found {cnt}!\nTarget start: {old[:120]!r}')
    return text.replace(old, new, 1)


def main():
    print('Reading HTML assets and clean original style/module from scratch...')
    with open(SRC_HTML, 'r', encoding='utf-8') as f:
        html = f.read()
    with open(os.path.join(SCRATCH, 'style.css'), 'r', encoding='utf-8') as f:
        orig_style = f.read()
    with open(os.path.join(SCRATCH, 'module.js'), 'r', encoding='utf-8') as f:
        orig_module_js = f.read()

    # Split into sections cleanly using untouched originals from scratch + assets from HTML
    style_start_idx = html.find('<style>')
    style_end_idx = html.find('</style>')
    body_start_idx = html.find('<body>')
    first_asset_idx = html.find('<script type="text/plain"')
    module_start_idx = html.find('<script type="module">')
    module_end_idx = html.rfind('</script>')

    assert style_start_idx > 0 and style_end_idx > style_start_idx and body_start_idx > style_end_idx
    assert first_asset_idx > body_start_idx and module_start_idx > first_asset_idx and module_end_idx > module_start_idx

    # orig_style begins with <style> and ends with </style>
    orig_style_no_close = orig_style[:orig_style.rfind('</style>')]
    head_and_style = html[:style_start_idx] + orig_style_no_close
    between_style_and_body = html[style_end_idx:body_start_idx]
    assets_blob = html[first_asset_idx:module_start_idx]
    module_js = orig_module_js
    tail_html = html[module_end_idx:]

    # =========================================================================
    # 1. CSS ADDITIONS (native rose/plum theme for language badge, FPS badge, EN build tag, low-fx perf)
    # =========================================================================
    extra_css = (
        'html[lang="en"] .loading h2:before{content:"BUILD 53"}'
        'html[lang="en"] .brand-second{margin-left:calc(var(--u) * 14.5)}'
        '.menu-lang{position:absolute;top:calc(var(--u) * 3.2);right:calc(var(--u) * 4);z-index:4;'
        'display:flex;align-items:center;gap:calc(var(--u) * .9);'
        'padding:4px 5px 4px calc(var(--u) * 1.4);border-radius:99px;'
        'background:linear-gradient(160deg,#461a39c9,#220a1fd9);'
        'border:1px solid rgba(255,190,214,.26);'
        'box-shadow:0 calc(var(--u) * 1.2) calc(var(--u) * 3) #0a000a66,inset 0 1px #ffffff14;'
        'color:#ffeef4d6;animation:menu-fade 1s ease .7s backwards;transition:opacity .3s ease,visibility 0s}'
        '.menu-lang .ico{width:calc(var(--u) * 2.1);height:calc(var(--u) * 2.1);color:var(--rose);flex:none}'
        '.menu-lang .seg{padding:3px;gap:2px;background:#ffffff14}'
        '.seg button{white-space:nowrap;padding:calc(var(--u) * .72) calc(var(--u) * 1.55)}'
        '.menu-lang .seg button{padding:calc(var(--u) * .52) calc(var(--u) * 1.45);'
        'font:800 max(11px,calc(var(--u) * 1.38))/1.2 var(--font);letter-spacing:.05em}'
        '.menu.dimmed .menu-lang,.pause.dimmed .menu-lang{opacity:0;visibility:hidden;pointer-events:none}'
        '.fps-badge{position:fixed;left:18px;bottom:14px;z-index:25;pointer-events:none;'
        'padding:4px 11px;border-radius:99px;'
        'font:800 12px/1.2 var(--font);font-variant-numeric:tabular-nums;letter-spacing:.04em;'
        'color:var(--blush);background:rgba(36,11,32,.68);'
        'border:1px solid rgba(255,190,214,.22);box-shadow:0 4px 14px rgba(10,0,10,.45)}'
        '#ui:has(>.menu,.pause)~.fps-badge{bottom:auto;top:calc(var(--u) * 3.2);left:calc(var(--u) * 4)}'
        'body.low-fx .menu-blur{backdrop-filter:none;-webkit-backdrop-filter:none}'
        'body.low-fx .petal.near{filter:none}'
    )
    head_and_style = head_and_style + extra_css

    # =========================================================================
    # 2. BOOTSTRAP + I18N RUNTIME + FAST ASSET UNPACKER (in <body>)
    # =========================================================================
    en_json = json.dumps(EN_EXACT, ensure_ascii=False, separators=(',', ':'))

    i18n_boot_js = f'''<body>
  <div id="app"></div>
  <div class="loading">
    <h2>Харуко ждёт</h2>
    <div class="barline"><i></i></div>
    <p>Открываем дверь…</p>
  </div>
<script>
(() => {{
  const EN = {en_json};
  const CYR_RE = /[А-Яа-яЁё]/;
  let savedLang = 'ru';
  try {{
    const raw = JSON.parse(localStorage.getItem('haruko-waits-v1') || '{{}}');
    if (raw && raw.settings && (raw.settings.lang === 'en' || raw.settings.lang === 'ru')) savedLang = raw.settings.lang;
  }} catch {{}}
  window.__hkLang = savedLang;
  window.__hkUsedCyr = false;
  window.__hkTexRedraws = [];

  const tr = (s) => {{
    if (typeof s !== 'string' || !s) return s;
    if (window.__hkLang !== 'en') return s;
    if (Object.prototype.hasOwnProperty.call(EN, s)) return EN[s];
    let m;
    if ((m = /^Распаковываем игру… (\\d+%)$/.exec(s))) return 'Unpacking game… ' + m[1];
    if ((m = /^Не получилось загрузиться: (.+)\\. Нужен браузер с WebGL 2\\.$/.exec(s))) return 'Failed to load: ' + m[1] + '. A browser with WebGL 2 is required.';
    if ((m = /^озвучка загружена \\((\\d+) реплик[аи]?\\)$/.exec(s))) return 'voice acting loaded (' + m[1] + ' lines)';
    if ((m = /^озвучено (\\d+) из (\\d+), остальное субтитрами$/.exec(s))) return m[1] + ' of ' + m[2] + ' lines voiced, rest via subtitles';
    if ((m = /^Найдена записка \\((\\d+)\\/4\\)$/.exec(s))) return 'Note found (' + m[1] + '/4)';
    if ((m = /^Получено: (.+)$/.exec(s))) return 'Obtained: ' + tr(m[1]);
    if ((m = /^Закрыть: (.+)$/.exec(s))) return 'Close: ' + tr(m[1]);
    if ((m = /^Открыть: (.+)$/.exec(s))) return 'Open: ' + tr(m[1]);
    if ((m = /^Чай «(.+)»$/.exec(s))) return tr(m[1]) + ' tea';
    if ((m = /^Рубильник «(.+)»$/.exec(s))) return 'Breaker "' + tr(m[1]) + '"';
    if ((m = /^Осколок (\\d+) из 3$/.exec(s))) return 'Shard ' + m[1] + ' of 3';
    if ((m = /^открыто (\\d+) из (\\d+)$/.exec(s))) return 'unlocked ' + m[1] + ' of ' + m[2];
    if ((m = /^Глава (\\d+)$/.exec(s))) return 'Chapter ' + m[1];
    if ((m = /^Концовка «(.+)»$/.exec(s))) return 'Ending "' + tr(m[1]) + '"';
    if ((m = /^(.+) · пары: ты (\\d+), Харуко (\\d+)$/.exec(s))) return tr(m[1]) + ' · pairs: you ' + m[2] + ', Haruko ' + m[3];
    if ((m = /^ТЫ (\\d+)$/.exec(s))) return 'YOU ' + m[1];
    if ((m = /^(\\d+) ХАРУКО$/.exec(s))) return m[1] + ' HARUKO';
    if ((m = /^сборка_(\\d+)$/.exec(s))) return 'build_' + m[1];
    return s;
  }};
  window.__hkTr = tr;
  window.__hkSetLang = (lang) => {{
    window.__hkLang = lang === 'en' ? 'en' : 'ru';
    document.documentElement.lang = window.__hkLang;
    document.title = tr('Харуко ждёт');
  }};
  window.__hkRefreshTextures = () => {{
    for (const fn of window.__hkTexRedraws) {{
      try {{ fn(); }} catch {{}}
    }}
  }};

  // Wrap 2D canvas text calls so every in-world texture/sign/screen translates seamlessly
  const _ft = CanvasRenderingContext2D.prototype.fillText;
  const _st = CanvasRenderingContext2D.prototype.strokeText;
  const _mt = CanvasRenderingContext2D.prototype.measureText;
  CanvasRenderingContext2D.prototype.fillText = function(text, x, y, mw) {{
    if (typeof text === 'string') {{
      if (CYR_RE.test(text)) window.__hkUsedCyr = true;
      text = tr(text);
    }}
    return mw !== undefined ? _ft.call(this, text, x, y, mw) : _ft.call(this, text, x, y);
  }};
  CanvasRenderingContext2D.prototype.strokeText = function(text, x, y, mw) {{
    if (typeof text === 'string') {{
      if (CYR_RE.test(text)) window.__hkUsedCyr = true;
      text = tr(text);
    }}
    return mw !== undefined ? _st.call(this, text, x, y, mw) : _st.call(this, text, x, y);
  }};
  CanvasRenderingContext2D.prototype.measureText = function(text) {{
    if (typeof text === 'string') {{
      if (CYR_RE.test(text)) window.__hkUsedCyr = true;
      text = tr(text);
    }}
    return _mt.call(this, text);
  }};

  // Apply initial language to page title & loading screen immediately
  window.__hkSetLang(savedLang);
  const initH2 = document.querySelector('.loading h2');
  const initP = document.querySelector('.loading p');
  if (initH2) initH2.textContent = tr('Харуко ждёт');
  if (initP) initP.textContent = tr('Открываем дверь…');

  // Asset unpacker (optimized yielding: ~16ms budget instead of 256 sequential timers)
  const nativeFetch = window.fetch.bind(window);
  const urls = new Map();
  const key = (u) => {{ const s = String(u && u.url ? u.url : u).split('#')[0].split('?')[0]; const i = s.indexOf('assets/'); return i < 0 ? null : s.slice(i); }};
  window.fetch = (input, init) => {{ const hit = urls.get(key(input)); return hit ? nativeFetch(hit, init) : nativeFetch(input, init); }};
  const src = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src');
  Object.defineProperty(HTMLImageElement.prototype, 'src', {{ get: src.get, set(v) {{ src.set.call(this, urls.get(key(v)) || v); }} }});
  const decode = (text) => {{
    const bytes = new Uint8Array(Math.floor(text.length / 4) * 3 - (text.endsWith('==') ? 2 : text.endsWith('=') ? 1 : 0));
    let at = 0;
    for (let i = 0; i < text.length; i += 1048576) {{
      const bin = atob(text.slice(i, i + 1048576));
      for (let k = 0; k < bin.length; k++) bytes[at++] = bin.charCodeAt(k);
    }}
    return bytes;
  }};
  window.__packReady = new Promise((resolve) => {{
    addEventListener('DOMContentLoaded', async () => {{
      const label = document.querySelector('.loading p'), bar = document.querySelector('.loading .barline i');
      const items = [...document.querySelectorAll('script[data-p]')];
      let t0 = performance.now();
      for (let i = 0; i < items.length; i++) {{
        const el = items[i];
        const blob = new Blob([decode(el.textContent)], {{ type: el.dataset.t }});
        urls.set(el.dataset.p, URL.createObjectURL(blob));
        el.remove();
        const now = performance.now();
        if (now - t0 > 18 || i === items.length - 1) {{
          if (label) label.textContent = tr('Распаковываем игру… ' + Math.round(((i + 1) / items.length) * 100) + '%');
          if (bar) bar.style.width = Math.round(((i + 1) / items.length) * 30) + '%';
          await new Promise((r) => setTimeout(r, 0));
          t0 = performance.now();
        }}
      }}
      resolve();
    }});
  }});
}})();</script>
'''

    # =========================================================================
    # 3. PATCHES IN module.js (FPS OPTIMIZATIONS + FULL I18N + STYLED UI)
    # =========================================================================
    js = module_js

    # --- 3.1 Top boot progress & error translation ---
    js = replace_once(
        js,
        'Pu=(g,A)=>{Ou.style.width=Math.round(g*100)+"%",A&&(dk.textContent=A)};',
        'Pu=(g,A)=>{Ou.style.width=Math.round(g*100)+"%",A&&(dk.textContent=window.__hkTr(A))};',
        'top_progress_tr'
    )
    js = replace_once(
        js,
        'dk.textContent="Не получилось загрузиться: "+g.message+". Нужен браузер с WebGL 2."',
        'dk.textContent=window.__hkTr("Не получилось загрузиться: "+g.message+". Нужен браузер с WebGL 2.")',
        'top_error_tr'
    )

    # --- 3.2 Optimized GLSL shaders (JS, U4 SSAO, K4 Blur, N4 Compose+Outlines, R4 Final) ---
    js = replace_once(
        js,
        '''vec3 viewPos(vec2 uv){ float d = texture2D(tDepth, uv).x; vec4 p = uInvProj * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
`,U4=`
precision highp float;
varying vec2 vUv; uniform vec2 uTexel; uniform float uRadius;
${JS}
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
void main(){
  vec3 P = viewPos(vUv);
  float depth = -P.z;
  if (depth > 14.0) { gl_FragColor = vec4(1.0); return; }
  vec3 l = viewPos(vUv - vec2(uTexel.x, 0)), r = viewPos(vUv + vec2(uTexel.x, 0));
  vec3 d = viewPos(vUv - vec2(0, uTexel.y)), u = viewPos(vUv + vec2(0, uTexel.y));
  vec3 dx = abs(l.z - P.z) < abs(r.z - P.z) ? P - l : r - P;
  vec3 dy = abs(d.z - P.z) < abs(u.z - P.z) ? P - d : u - P;
  vec3 N = normalize(cross(dx, dy));
  float rot = ign(gl_FragCoord.xy) * 6.2831853;
  vec3 up = abs(N.z) < 0.9 ? vec3(0,0,1) : vec3(1,0,0);
  vec3 T = normalize(cross(up, N)), B = cross(N, T);
  float occ = 0.0;
  const int S = 14;
  for (int i = 0; i < S; i++) {
    float fi = float(i);
    float a = fi * 2.39996 + rot;
    float t = (fi + 0.5) / float(S);
    float rr = uRadius * mix(0.12, 1.0, t * t);
    float h = sqrt(1.0 - t * 0.85);
    vec3 dir = T * cos(a) * sqrt(1.0 - h*h) + B * sin(a) * sqrt(1.0 - h*h) + N * h;
    vec3 S3 = P + dir * rr;
    vec4 c = uProj * vec4(S3, 1.0);
    vec2 suv = c.xy / c.w * 0.5 + 0.5;
    if (suv.x < 0.0 || suv.x > 1.0 || suv.y < 0.0 || suv.y > 1.0) continue;
    float sz = viewPos(suv).z;
    float range = smoothstep(0.0, 1.0, uRadius / max(abs(P.z - sz), 0.0001));
    occ += step(S3.z + 0.018, sz) * range;
  }
  float ao = 1.0 - occ / float(S);
  gl_FragColor = vec4(vec3(clamp(ao, 0.0, 1.0)), 1.0);
}`,K4=`
varying vec2 vUv; uniform sampler2D tInput; uniform vec2 uDir;
${JS}
void main(){
  float center = linDepth(vUv);
  float sum = 0.0, wsum = 0.0;
  for (int i = -3; i <= 3; i++) {
    vec2 uv = vUv + uDir * float(i);
    float w = exp(-float(i*i) / 8.0) * exp(-abs(linDepth(uv) - center) * 22.0 / max(center, 0.5));
    sum += texture2D(tInput, uv).r * w; wsum += w;
  }
  gl_FragColor = vec4(vec3(sum / max(wsum, 1e-4)), 1.0);
}`,N4=`
varying vec2 vUv;
uniform sampler2D tColor; uniform sampler2D tAO; uniform vec2 uTexel;
uniform float uAOStrength; uniform float uOutline; uniform vec3 uAOColor;
${JS}
vec3 nrm(vec2 uv){ vec3 p = viewPos(uv); vec3 r = viewPos(uv + vec2(uTexel.x,0)); vec3 u = viewPos(uv + vec2(0,uTexel.y)); return normalize(cross(r - p, u - p)); }
void main(){
  vec3 col = texture2D(tColor, vUv).rgb;
  float ao = texture2D(tAO, vUv).r;
  float luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
  float aoMix = (1.0 - ao) * uAOStrength * (1.0 - smoothstep(0.9, 2.0, luma));
  col *= mix(vec3(1.0), uAOColor, clamp(aoMix, 0.0, 1.0));
  if (uOutline > 0.001) {
    float c = linDepth(vUv);
    vec2 t = uTexel;
    float l = linDepth(vUv - vec2(t.x,0)), r = linDepth(vUv + vec2(t.x,0));
    float u = linDepth(vUv + vec2(0,t.y)), d = linDepth(vUv - vec2(0,t.y));
    // вторая производная обратной глубины — на наклонных плоскостях равна нулю
    float ic = 1.0/c;
    float lap = abs(1.0/l + 1.0/r - 2.0*ic) + abs(1.0/u + 1.0/d - 2.0*ic);
    float edgeD = smoothstep(0.008, 0.026, lap / ic);
    vec3 n0 = nrm(vUv), n1 = nrm(vUv + vec2(t.x, 0)), n2 = nrm(vUv + vec2(0, t.y));
    float edgeN = smoothstep(0.28, 0.6, max(1.0 - dot(n0,n1), 1.0 - dot(n0,n2)));
    float edge = max(edgeD, edgeN * 0.55) * (1.0 - smoothstep(4.0, 11.0, c));
    col = mix(col, col * vec3(0.5, 0.33, 0.44), edge * uOutline);
  }
  gl_FragColor = vec4(col, 1.0);
}`''',
        '''vec3 viewPosD(vec2 uv, float z){ return vec3((uv * 2.0 - 1.0) * vec2(uInvProj[0][0], uInvProj[1][1]) * z, -z); }
vec3 viewPos(vec2 uv){ return viewPosD(uv, linDepth(uv)); }
`,U4=`
precision highp float;
varying vec2 vUv; uniform vec2 uTexel; uniform float uRadius;
${JS}
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
void main(){
  float depth = linDepth(vUv);
  if (depth > 14.0) { gl_FragColor = vec4(1.0); return; }
  vec3 P = viewPosD(vUv, depth);
  vec3 l = viewPos(vUv - vec2(uTexel.x, 0.0)), r = viewPos(vUv + vec2(uTexel.x, 0.0));
  vec3 d = viewPos(vUv - vec2(0.0, uTexel.y)), u = viewPos(vUv + vec2(0.0, uTexel.y));
  vec3 dx = abs(l.z - P.z) < abs(r.z - P.z) ? P - l : r - P;
  vec3 dy = abs(d.z - P.z) < abs(u.z - P.z) ? P - d : u - P;
  vec3 N = normalize(cross(dx, dy));
  float rot = ign(gl_FragCoord.xy) * 6.2831853;
  vec3 up = abs(N.z) < 0.9 ? vec3(0.0,0.0,1.0) : vec3(1.0,0.0,0.0);
  vec3 T = normalize(cross(up, N)), B = cross(N, T);
  float occ = 0.0;
  const int S = 14;
  for (int i = 0; i < S; i++) {
    float fi = float(i);
    float a = fi * 2.39996 + rot;
    float t = (fi + 0.5) / float(S);
    float rr = uRadius * mix(0.12, 1.0, t * t);
    float h = sqrt(1.0 - t * 0.85);
    float sh = sqrt(max(0.0, 1.0 - h * h));
    vec3 dir = (T * cos(a) + B * sin(a)) * sh + N * h;
    vec3 S3 = P + dir * rr;
    vec2 suv = (vec2(S3.x * uProj[0][0], S3.y * uProj[1][1]) / max(-S3.z, 0.001)) * 0.5 + 0.5;
    if (suv.x < 0.0 || suv.x > 1.0 || suv.y < 0.0 || suv.y > 1.0) continue;
    float sz = -linDepth(suv);
    float range = smoothstep(0.0, 1.0, uRadius / max(abs(P.z - sz), 0.0001));
    occ += step(S3.z + 0.018, sz) * range;
  }
  float ao = 1.0 - occ / float(S);
  gl_FragColor = vec4(vec3(clamp(ao, 0.0, 1.0)), 1.0);
}`,K4=`
varying vec2 vUv; uniform sampler2D tInput; uniform vec2 uDir;
${JS}
void main(){
  float center = linDepth(vUv);
  float invC = 22.0 / max(center, 0.5);
  float sum = 0.0, wsum = 0.0;
  for (int i = -3; i <= 3; i++) {
    vec2 uv = vUv + uDir * float(i);
    float w = exp(-float(i*i) * 0.125 - abs(linDepth(uv) - center) * invC);
    sum += texture2D(tInput, uv).r * w; wsum += w;
  }
  gl_FragColor = vec4(vec3(sum / max(wsum, 1e-4)), 1.0);
}`,N4=`
varying vec2 vUv;
uniform sampler2D tColor; uniform sampler2D tAO; uniform vec2 uTexel;
uniform float uAOStrength; uniform float uOutline; uniform vec3 uAOColor;
${JS}
void main(){
  vec3 col = texture2D(tColor, vUv).rgb;
  if (uAOStrength > 0.001) {
    float ao = texture2D(tAO, vUv).r;
    float luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
    float aoMix = (1.0 - ao) * uAOStrength * (1.0 - smoothstep(0.9, 2.0, luma));
    col *= mix(vec3(1.0), uAOColor, clamp(aoMix, 0.0, 1.0));
  }
  if (uOutline > 0.001) {
    float c = linDepth(vUv);
    if (c < 11.0) {
      vec2 t = uTexel;
      vec2 uvL = vUv - vec2(t.x, 0.0), uvR = vUv + vec2(t.x, 0.0);
      vec2 uvU = vUv + vec2(0.0, t.y), uvD = vUv - vec2(0.0, t.y);
      float l = linDepth(uvL), r = linDepth(uvR), u = linDepth(uvU), d = linDepth(uvD);
      float ic = 1.0 / c;
      float lap = abs(1.0/l + 1.0/r - 2.0*ic) + abs(1.0/u + 1.0/d - 2.0*ic);
      float edgeD = smoothstep(0.008, 0.026, lap / ic);
      vec3 p0 = viewPosD(vUv, c), pR = viewPosD(uvR, r), pU = viewPosD(uvU, u);
      vec3 pRR = viewPos(vUv + vec2(t.x * 2.0, 0.0));
      vec3 pRU = viewPos(vUv + t);
      vec3 pUU = viewPos(vUv + vec2(0.0, t.y * 2.0));
      vec3 n0 = normalize(cross(pR - p0, pU - p0));
      vec3 n1 = normalize(cross(pRR - pR, pRU - pR));
      vec3 n2 = normalize(cross(pRU - pU, pUU - pU));
      float edgeN = smoothstep(0.28, 0.6, max(1.0 - dot(n0,n1), 1.0 - dot(n0,n2)));
      float edge = max(edgeD, edgeN * 0.55) * (1.0 - smoothstep(4.0, 11.0, c));
      col = mix(col, col * vec3(0.5, 0.33, 0.44), edge * uOutline);
    }
  }
  gl_FragColor = vec4(col, 1.0);
}`''',
        'opt_ssao_blur_compose_shaders'
    )

    # Optimize R4 final shader: avoid 3x tColor fetches when uChroma == 0, skip tBloom fetch when uBloom == 0
    js = replace_once(
        js,
        '''  vec2 dir = uv - 0.5;
  float ca = uChroma * (0.35 + dot(dir, dir) * 2.0) * 0.012;
  vec3 col;
  col.r = texture2D(tColor, uv + dir * ca).r;
  col.g = texture2D(tColor, uv).g;
  col.b = texture2D(tColor, uv - dir * ca).b;
  vec3 bloom = texture2D(tBloom, uv).rgb;
  col += bloom * uBloom;''',
        '''  vec3 col;
  if (uChroma > 0.0001) {
    vec2 dir = uv - 0.5;
    float ca = uChroma * (0.35 + dot(dir, dir) * 2.0) * 0.012;
    col.r = texture2D(tColor, uv + dir * ca).r;
    col.g = texture2D(tColor, uv).g;
    col.b = texture2D(tColor, uv - dir * ca).b;
  } else {
    col = texture2D(tColor, uv).rgb;
  }
  if (uBloom > 0.0001) col += texture2D(tBloom, uv).rgb * uBloom;''',
        'opt_final_shader'
    )

    # --- 3.3 Optimize m4 post-processing pipeline (configurable MSAA, skip disabled bloom/compose/SSAO) ---
    js = replace_once(
        js,
        '''setSize(A,I,C){const i=Math.max(2,Math.floor(A*C)),B=Math.max(2,Math.floor(I*C));this.size.set(i,B),this.dispose();const o={type:Yo,depthBuffer:!1},Q=new Fi(i,B,{type:Yo,samples:4,stencilBuffer:!0});Q.depthTexture=new pS(i,B,e0),Q.depthTexture.format=E0;const t=Math.max(1,i>>1),e=Math.max(1,B>>1),E={depthBuffer:!1},s=new Fi(i,B,o),a=new Fi(t,e,E),n=new Fi(t,e,E),r=[];let l=t,h=e;for(let D=0;D<5;D++)r.push(new Fi(l,h,o)),l=Math.max(1,l>>1),h=Math.max(1,h>>1);const c=new Fi(t,e,E);this.targets={scene:Q,composed:s,aoA:a,aoB:n,mips:r,mask:c}}dispose(){if(!this.targets)return;const{scene:A,composed:I,aoA:C,aoB:i,mips:B,mask:o}=this.targets;for(const Q of[A,I,C,i,o,...B])Q.dispose();this.targets=null}render(A,I,C=null){const i=this.renderer,B=this.targets,o=(l,h)=>{i.setRenderTarget(h),l.quad.render(i)};i.setRenderTarget(B.scene),i.clear(),i.render(A,I);for(const l of[this.ao,this.blur,this.compose])l.u.tDepth.value=B.scene.depthTexture,l.u.uCam.value.set(I.near,I.far),l.u.uInvProj.value.copy(I.projectionMatrixInverse),l.u.uProj.value.copy(I.projectionMatrix);const Q=this.options;Q.ssao?(this.ao.u.uTexel.value.set(1/this.size.x,1/this.size.y),o(this.ao,B.aoA),this.blur.u.tInput.value=B.aoA.texture,this.blur.u.uDir.value.set(2/this.size.x,0),o(this.blur,B.aoB),this.blur.u.tInput.value=B.aoB.texture,this.blur.u.uDir.value.set(0,2/this.size.y),o(this.blur,B.aoA)):(i.setRenderTarget(B.aoA),i.setClearColor(16777215,1),i.clear(),i.setClearColor(0,1)),this.compose.u.tColor.value=B.scene.texture,this.compose.u.tAO.value=B.aoA.texture,this.compose.u.uTexel.value.set(1/this.size.x,1/this.size.y);const t=this.compose.u.uOutline.value;Q.outlines||(this.compose.u.uOutline.value=0),o(this.compose,B.composed),this.compose.u.uOutline.value=t;let e=B.composed.texture,E=this.size.x,s=this.size.y;for(let l=0;l<B.mips.length;l++)this.down.u.tInput.value=e,this.down.u.uTexel.value.set(1/E,1/s),this.down.u.uThreshold.value=l===0?1.15:0,o(this.down,B.mips[l]),e=B.mips[l].texture,E=B.mips[l].width,s=B.mips[l].height;const a=i.autoClear;i.autoClear=!1;for(let l=B.mips.length-1;l>0;l--)this.up.u.tInput.value=B.mips[l].texture,this.up.u.uTexel.value.set(1/B.mips[l].width,1/B.mips[l].height),o(this.up,B.mips[l-1]);i.autoClear=a;const n=this.highlight?1:0;this.final.u.uHighlight.value+=(n-this.final.u.uHighlight.value)*.25,this.highlight&&this.renderMask(A,I),this.final.u.tMask.value=B.mask.texture,this.final.u.tColor.value=B.composed.texture,this.final.u.tBloom.value=B.mips[0].texture,this.final.u.uRes.value.copy(this.size);const r=this.final.u.uBloom.value;this.final.u.uBloom.value=Q.bloom?r*.35:0,o(this.final,C),this.final.u.uBloom.value=r,i.setRenderTarget(null)}}''',
        '''setSize(A,I,C,msaa=2,bloomMips=4){const i=Math.max(2,Math.floor(A*C)),B=Math.max(2,Math.floor(I*C));this.size.set(i,B),this.dispose();const o={type:Yo,depthBuffer:!1},Q=new Fi(i,B,{type:Yo,samples:msaa,stencilBuffer:!0});Q.depthTexture=new pS(i,B,e0),Q.depthTexture.format=E0;const t=Math.max(1,i>>1),e=Math.max(1,B>>1),E={depthBuffer:!1},s=new Fi(i,B,o),a=new Fi(t,e,E),n=new Fi(t,e,E),r=[];let l=t,h=e;for(let D=0;D<bloomMips;D++)r.push(new Fi(l,h,o)),l=Math.max(1,l>>1),h=Math.max(1,h>>1);const c=new Fi(t,e,E);if(!this._blackTex){const bc=document.createElement("canvas");bc.width=bc.height=1,this._blackTex=new $g(bc)}this.targets={scene:Q,composed:s,aoA:a,aoB:n,mips:r,mask:c}}dispose(){if(!this.targets)return;const{scene:A,composed:I,aoA:C,aoB:i,mips:B,mask:o}=this.targets;for(const Q of[A,I,C,i,o,...B])Q.dispose();this.targets=null}render(A,I,C=null){const i=this.renderer,B=this.targets,o=(l,h)=>{i.setRenderTarget(h),l.quad.render(i)};i.setRenderTarget(B.scene),i.clear(),i.render(A,I);const Q=this.options,useAO=!!Q.ssao,useOut=!!Q.outlines&&this.compose.u.uOutline.value>.001,useComp=useAO||useOut;if(useComp){const list=useAO?[this.ao,this.blur,this.compose]:[this.compose];for(const l of list)l.u.tDepth.value=B.scene.depthTexture,l.u.uCam.value.set(I.near,I.far),l.u.uInvProj.value.copy(I.projectionMatrixInverse),l.u.uProj.value.copy(I.projectionMatrix)}if(useAO){this.ao.u.uTexel.value.set(1/this.size.x,1/this.size.y),o(this.ao,B.aoA),this.blur.u.tInput.value=B.aoA.texture,this.blur.u.uDir.value.set(2/this.size.x,0),o(this.blur,B.aoB),this.blur.u.tInput.value=B.aoB.texture,this.blur.u.uDir.value.set(0,2/this.size.y),o(this.blur,B.aoA)}let colorTex=B.scene.texture;if(useComp){this.compose.u.tColor.value=B.scene.texture,this.compose.u.tAO.value=B.aoA.texture,this.compose.u.uTexel.value.set(1/this.size.x,1/this.size.y);const t=this.compose.u.uOutline.value,tAO=this.compose.u.uAOStrength.value;useOut||(this.compose.u.uOutline.value=0),useAO||(this.compose.u.uAOStrength.value=0),o(this.compose,B.composed),this.compose.u.uOutline.value=t,this.compose.u.uAOStrength.value=tAO,colorTex=B.composed.texture}const r=this.final.u.uBloom.value,useBloom=!!Q.bloom&&r>.001&&B.mips.length>0;if(useBloom){let e=colorTex,E=this.size.x,s=this.size.y;for(let l=0;l<B.mips.length;l++)this.down.u.tInput.value=e,this.down.u.uTexel.value.set(1/E,1/s),this.down.u.uThreshold.value=l===0?1.15:0,o(this.down,B.mips[l]),e=B.mips[l].texture,E=B.mips[l].width,s=B.mips[l].height;const a=i.autoClear;i.autoClear=!1;for(let l=B.mips.length-1;l>0;l--)this.up.u.tInput.value=B.mips[l].texture,this.up.u.uTexel.value.set(1/B.mips[l].width,1/B.mips[l].height),o(this.up,B.mips[l-1]);i.autoClear=a}const n=this.highlight?1:0;this.final.u.uHighlight.value+=(n-this.final.u.uHighlight.value)*.25,n===0&&this.final.u.uHighlight.value<.005&&(this.final.u.uHighlight.value=0),this.highlight&&this.renderMask(A,I),this.final.u.tMask.value=B.mask.texture,this.final.u.tColor.value=colorTex,this.final.u.tBloom.value=useBloom?B.mips[0].texture:this._blackTex,this.final.u.uRes.value.copy(this.size);this.final.u.uBloom.value=useBloom?r*.35:0,o(this.final,C),this.final.u.uBloom.value=r,i.setRenderTarget(null)}}''',
        'opt_m4_post_pipeline'
    )

    # Add uSkySimple to global uniforms xI
    js = replace_once(
        js,
        'const xI={uTime:{value:0},',
        'const xI={uTime:{value:0},uSkySimple:{value:0},',
        'add_uSkySimple_uniform'
    )

    # --- 3.4 Quality Presets YE + Engine H4 (preserveDrawingBuffer:!1, smart shadows, pause throttle, FPS badge) ---
    js = replace_once(
        js,
        '''const YE={high:{pixelRatio:1.25,shadow:4096,lampShadow:1024,ssao:!0,label:"Высокое"},medium:{pixelRatio:1,shadow:2048,lampShadow:512,ssao:!0,label:"Среднее"},low:{pixelRatio:.75,shadow:1024,lampShadow:512,ssao:!1,label:"Низкое"}};class H4{constructor(A){this.container=A,this.renderer=new nM({antialias:!1,stencil:!0,powerPreference:"high-performance",preserveDrawingBuffer:!0}),this.renderer.shadowMap.enabled=!0,this.renderer.shadowMap.type=pk,this.renderer.info.autoReset=!1,A.appendChild(this.renderer.domElement),this.scene=new lS,this.scene.background=new HA("#000000"),this.camera=new Bi(70,1,.05,120),this.post=new m4(this.renderer),this.viewport=new WA(1,1),this.quality="high",this.updaters=[],this.overlays=[],this.paused=!1,this.time=0,this.fps=60,this._last=performance.now(),this.renderEnabled=!0,addEventListener("resize",()=>this.resize()),this.resize()}setQuality(A){YE[A]&&(this.quality=A,this.post.options.ssao=this.userSSAO!==!1&&YE[A].ssao,this.resize(),this.scene.traverse(I=>{if(!I.isLight||!I.shadow||!I.castShadow)return;const C=I.isDirectionalLight?YE[A].shadow:YE[A].lampShadow;I.shadow.mapSize.set(C,C),I.shadow.map?.dispose(),I.shadow.map=null}))}resize(){const A=this.container.clientWidth||innerWidth,I=this.container.clientHeight||innerHeight,C=YE[this.quality],i=Math.min(devicePixelRatio||1,C.pixelRatio);this.renderer.setPixelRatio(i),this.renderer.setSize(A,I),this.camera.aspect=A/I,this.camera.updateProjectionMatrix(),this.viewport.set(A*i,I*i),this.post.setSize(A,I,i)}compile(){const A=this.renderer.getRenderTarget();this.renderer.setRenderTarget(this.post.targets.scene);const I=this.renderer.compileAsync(this.scene,this.camera);return this.renderer.setRenderTarget(A),I}onUpdate(A){return this.updaters.push(A),()=>{this.updaters=this.updaters.filter(I=>I!==A)}}step(A){xI.uTime.value+=this.paused?0:A,this.paused||(this.time+=A);for(const I of this.updaters)I(this.paused?0:A,this.time,A);this.post.final.u.uTime.value=xI.uTime.value}scheduleShadows(){this.frame=(this.frame||0)+1,(this.frame%45===1||!this.shadowLights)&&(this.shadowLights=[],this.scene.traverse(I=>{I.isLight&&I.castShadow&&this.shadowLights.push(I)}));const A=this.shadowLights.filter(I=>!I.isDirectionalLight&&I.visible);for(const I of this.shadowLights){if(I.shadow.autoUpdate=!1,!I.visible)continue;((I.isDirectionalLight?this.frame%3===0:A[Math.floor(this.frame/6)%A.length]===I&&this.frame%6===1)||this.frame<8||!I.shadow.map)&&(I.shadow.needsUpdate=!0)}}render(){this.renderEnabled&&(this.scheduleShadows(),this.renderer.info.reset(),this.post.render(this.scene,this.camera))}start(){const A=()=>{const I=performance.now(),C=(I-this._last)/1e3;this._last=I;const i=Math.min(C,.05);this.fps+=(1/Math.max(C,.001)-this.fps)*.05,this.step(i),this.render()};this.renderer.setAnimationLoop(A)}}''',
        '''const YE={max:{pixelRatio:2,shadow:4096,lampShadow:1024,msaa:4,bloomMips:5,skyDetail:1,mirror:1,ssao:!0,label:"Макс."},high:{pixelRatio:1.25,shadow:4096,lampShadow:1024,msaa:4,bloomMips:5,skyDetail:1,mirror:1,ssao:!0,label:"Высокое"},medium:{pixelRatio:1,shadow:2048,lampShadow:512,msaa:2,bloomMips:4,skyDetail:1,mirror:1,ssao:!0,label:"Среднее"},low:{pixelRatio:.85,shadow:1024,lampShadow:512,msaa:0,bloomMips:3,skyDetail:0,mirror:0,ssao:!1,label:"Низкое"}};class H4{constructor(A){this.container=A,this.renderer=new nM({antialias:!1,stencil:!0,powerPreference:"high-performance",preserveDrawingBuffer:!1}),this.renderer.shadowMap.enabled=!0,this.renderer.shadowMap.type=pk,this.renderer.info.autoReset=!1,A.appendChild(this.renderer.domElement),this.scene=new lS,this.scene.background=new HA("#000000"),this.camera=new Bi(70,1,.05,120),this.post=new m4(this.renderer),this.viewport=new WA(1,1),this.quality="max",this.renderScale=1,this.updaters=[],this.overlays=[],this.paused=!1,this.time=0,this.fps=60,this._last=performance.now(),this._fpsAt=0,this._fpsEl=null,this.showFps=!1,this._pauseDirty=!0,this._pauseRenderedAt=0,this._shadowDirty=!0,this._appliedQuality=null,this._appliedScale=null,this.renderEnabled=!0,addEventListener("resize",()=>this.resize()),this.resize()}setShowFps(A){this.showFps=!!A,A?this._fpsEl||(this._fpsEl=document.createElement("div"),this._fpsEl.className="fps-badge",this._fpsEl.textContent="60 FPS",document.body.appendChild(this._fpsEl)):this._fpsEl&&(this._fpsEl.remove(),this._fpsEl=null)}setQuality(A,scale=this.renderScale){if(!YE[A])A="max";const C=YE[A],changed=this._appliedQuality!==A||this._appliedScale!==scale;this.quality=A,this.renderScale=scale,this.post.options.ssao=this.userSSAO!==!1&&C.ssao,xI.uSkySimple.value=C.skyDetail?0:1,document.body.classList.toggle("low-fx",!C.skyDetail),this._pauseDirty=!0;if(changed){this._appliedQuality=A,this._appliedScale=scale,this.renderer.shadowMap.type=pk,this.resize(),this._shadowDirty=!0,this.scene.traverse(I=>{if(!I.isLight||!I.shadow||!I.castShadow)return;const sz=I.isDirectionalLight?C.shadow:C.lampShadow;if(I.shadow.mapSize.x!==sz||I.shadow.mapSize.y!==sz){I.shadow.mapSize.set(sz,sz),I.shadow.map?.dispose(),I.shadow.map=null}})}}resize(){const A=this.container.clientWidth||innerWidth,I=this.container.clientHeight||innerHeight,C=YE[this.quality]||YE.max,i=Math.max(.5,Math.min(devicePixelRatio||1,C.pixelRatio)*(this.renderScale||1));this.renderer.setPixelRatio(i),this.renderer.setSize(A,I),this.camera.aspect=A/I,this.camera.updateProjectionMatrix(),this.viewport.set(A*i,I*i),this.post.setSize(A,I,i,C.msaa,C.bloomMips),this._pauseDirty=!0}compile(){const A=this.renderer.getRenderTarget();this.renderer.setRenderTarget(this.post.targets.scene);const I=this.renderer.compileAsync(this.scene,this.camera);return this.renderer.setRenderTarget(A),I}onUpdate(A){return this.updaters.push(A),()=>{this.updaters=this.updaters.filter(I=>I!==A)}}step(A){xI.uTime.value+=this.paused?0:A,this.paused||(this.time+=A);for(const I of this.updaters)I(this.paused?0:A,this.time,A);this.post.final.u.uTime.value=xI.uTime.value}scheduleShadows(){if(!this.renderer.shadowMap.enabled)return;this.frame=(this.frame||0)+1;if(this._shadowDirty||this.frame%90===1||!this.shadowLights){this.shadowLights=[],this.scene.traverse(I=>{I.isLight&&I.castShadow&&this.shadowLights.push(I)})}const force=this._shadowDirty||this.frame<8;this._shadowDirty=!1;const A=this.shadowLights.filter(I=>!I.isDirectionalLight&&I.visible&&I.intensity>.01);for(const I of this.shadowLights){if(I.shadow.autoUpdate=!1,!I.visible||I.intensity<=.01)continue;((I.isDirectionalLight?this.frame%4===0:A.length&&A[Math.floor(this.frame/8)%A.length]===I&&this.frame%8===1)||force||!I.shadow.map)&&(I.shadow.needsUpdate=!0)}}render(){if(!this.renderEnabled)return;if(this.paused){const now=performance.now();if(!this._pauseDirty&&now-this._pauseRenderedAt<250)return;this._pauseDirty=!1,this._pauseRenderedAt=now}else this.scheduleShadows();this.renderer.info.reset(),this.post.render(this.scene,this.camera)}start(){const A=()=>{const I=performance.now(),C=(I-this._last)/1e3;this._last=I;const i=Math.min(C,.05);this.fps+=(1/Math.max(C,.001)-this.fps)*.08,this._fpsEl&&I-this._fpsAt>250&&(this._fpsAt=I,this._fpsEl.textContent=Math.round(this.fps)+" FPS"),this.step(i),this.render()};this.renderer.setAnimationLoop(A)}}''',
        'opt_YE_and_H4'
    )

    # --- 3.5 Settings defaults Qw (default quality:"max", add lang, renderScale, showFps) + auto-upgrade saved quality once ---
    js = replace_once(
        js,
        'const lM="haruko-waits-v1",Qw={quality:"high",shadows:!0,outlines:!0,postfx:!0,ssao:!0,sensitivity:1,fov:72,headBob:!0,invertY:!1,master:.9,voice:1,sfx:.85,ambience:.8,music:.6,subtitles:!0,subSize:22};function v4(){try{const g=JSON.parse(localStorage.getItem(lM)||"{}");return{settings:{...Qw,...g.settings||{}},checkpoint:g.checkpoint||null,chapters:g.chapters||[],endings:g.endings||[],seen:g.seen||{}}}catch{return{settings:{...Qw},checkpoint:null,chapters:[],endings:[],seen:{}}}}',
        'const lM="haruko-waits-v1",Qw={quality:"max",renderScale:1,shadows:!0,outlines:!0,postfx:!0,ssao:!0,showFps:!1,lang:"ru",sensitivity:1,fov:72,headBob:!0,invertY:!1,master:.9,voice:1,sfx:.85,ambience:.8,music:.6,subtitles:!0,subSize:22};function v4(){try{const g=JSON.parse(localStorage.getItem(lM)||"{}");const st={...Qw,...g.settings||{}};if(!st._qMax){st.quality="max",st.renderScale=1,st._qMax=1}if(!YE[st.quality])st.quality="max";return{settings:st,checkpoint:g.checkpoint||null,chapters:g.chapters||[],endings:g.endings||[],seen:g.seen||{}}}catch{return{settings:{...Qw,_qMax:1},checkpoint:null,chapters:[],endings:[],seen:{}}}}',
        'settings_defaults_Qw'
    )

    # --- 3.6 UI class Wm localization + live applyLang() ---
    js = replace_once(
        js,
        '''this.keysEl.innerHTML="WASD — ходить · Shift — быстрее<br>E или клик — взаимодействие<br>C — присесть · Q / R — выглянуть<br>Tab — вещи · Esc — пауза",this.chapterEl=bA("div","chapter",this.root),this.thoughtEl=bA("div","thoughtline",this.root),this.sub=bA("div","subtitle",this.root),this.subWho=bA("div","who",this.sub,"Харуко"),this.subText=bA("div","text",this.sub),this.subSkip=bA("div","skip",this.sub,"пробел — дальше"),this.meter=bA("div","stealth-meter hidden",this.root),this.meterFill=bA("i","",this.meter),this.lockEl=bA("div","lockhint hidden",this.root,"Щёлкни, чтобы осмотреться"),this.modalStack=[],this.subtitlesEnabled=!0,this.choiceEl=null}''',
        '''this.keysEl.innerHTML=window.__hkTr("WASD — ходить · Shift — быстрее<br>E или клик — взаимодействие<br>C — присесть · Q / R — выглянуть<br>Tab — вещи · Esc — пауза"),this.chapterEl=bA("div","chapter",this.root),this.thoughtEl=bA("div","thoughtline",this.root),this.sub=bA("div","subtitle",this.root),this.subWho=bA("div","who",this.sub,window.__hkTr("Харуко")),this.subText=bA("div","text",this.sub),this.subSkip=bA("div","skip",this.sub,window.__hkTr("пробел — дальше")),this.meter=bA("div","stealth-meter hidden",this.root),this.meterFill=bA("i","",this.meter),this.lockEl=bA("div","lockhint hidden",this.root,window.__hkTr("Щёлкни, чтобы осмотреться")),this.modalStack=[],this.subtitlesEnabled=!0,this.choiceEl=null,this._rawObjective="",this._rawObjectiveCount="",this._rawPrompt=""}applyLang(){this.keysEl.innerHTML=window.__hkTr("WASD — ходить · Shift — быстрее<br>E или клик — взаимодействие<br>C — присесть · Q / R — выглянуть<br>Tab — вещи · Esc — пауза"),this.subSkip.textContent=window.__hkTr("пробел — дальше"),this.lockEl.textContent=window.__hkTr("Щёлкни, чтобы осмотреться"),this._rawObjective&&this.objective(this._rawObjective,this._rawObjectiveCount),this._rawPrompt&&this.setPrompt(this._rawPrompt)}''',
        'Wm_constructor_and_applyLang'
    )
    js = replace_once(
        js,
        'setPrompt(A){A&&(this.promptText.textContent=A),this.promptEl.classList.toggle("show",!!A),this.reticle.classList.toggle("active",!!A)}objective(A,I){if(this.currentObjective=A||"",!A){this.objectiveEl.classList.remove("show");return}this.objectiveEl.textContent=A,I&&bA("span","count",this.objectiveEl,I),this.objectiveEl.classList.add("show")}',
        'setPrompt(A){this._rawPrompt=A||"",A&&(this.promptText.textContent=window.__hkTr(A)),this.promptEl.classList.toggle("show",!!A),this.reticle.classList.toggle("active",!!A)}objective(A,I){if(this._rawObjective=A||"",this._rawObjectiveCount=I||"",this.currentObjective=A?window.__hkTr(A):"",!A){this.objectiveEl.classList.remove("show");return}this.objectiveEl.textContent=this.currentObjective,I&&bA("span","count",this.objectiveEl,I),this.objectiveEl.classList.add("show")}',
        'Wm_prompt_objective'
    )
    js = replace_once(
        js,
        'subtitle(A,{style:I="",who:C="Харуко",force:i=!1}={}){if(!this.subtitlesEnabled&&!i&&I!=="thought")return this.sub.classList.remove("show"),()=>{};this.sub.className="subtitle show "+I,this.subWho.textContent=C,this.subText.textContent="";const B=A.split(" "),o=A.length;',
        'subtitle(A,{style:I="",who:C="Харуко",force:i=!1}={}){if(!this.subtitlesEnabled&&!i&&I!=="thought")return this.sub.classList.remove("show"),()=>{};const T=window.__hkTr(A);this.sub.className="subtitle show "+I,this.subWho.textContent=window.__hkTr(C),this.subText.textContent="";const B=T.split(" "),o=T.length;',
        'Wm_subtitle'
    )
    js = replace_once(
        js,
        'choices(A,{question:I}={}){this.clearChoices();const C=bA("div",this.root.querySelector(".vn")?"choices high":"choices",this.root);return I&&bA("div","question",C,I),this.choiceEl=C,document.exitPointerLock?.(),new Promise(i=>{const B=Q=>{this.choiceEl===C&&(removeEventListener("keydown",o),this.clearChoices(),i(A[Q]))},o=Q=>{const t=Number(Q.key);t>=1&&t<=A.length&&!this.paused&&B(t-1)};A.forEach((Q,t)=>{const e=bA("button","choice",C,Q.text);',
        'choices(A,{question:I}={}){this.clearChoices();const C=bA("div",this.root.querySelector(".vn")?"choices high":"choices",this.root);return I&&bA("div","question",C,window.__hkTr(I)),this.choiceEl=C,document.exitPointerLock?.(),new Promise(i=>{const B=Q=>{this.choiceEl===C&&(removeEventListener("keydown",o),this.clearChoices(),i(A[Q]))},o=Q=>{const t=Number(Q.key);t>=1&&t<=A.length&&!this.paused&&B(t-1)};A.forEach((Q,t)=>{const e=bA("button","choice",C,window.__hkTr(Q.text));',
        'Wm_choices'
    )
    js = replace_once(
        js,
        'async chapter(A,I,{duration:C=3400,glitch:i=!1}={}){this.chapterEl.innerHTML="",bA("small","",this.chapterEl,A),bA("h2","",this.chapterEl,I),',
        'async chapter(A,I,{duration:C=3400,glitch:i=!1}={}){this.chapterEl.innerHTML="",bA("small","",this.chapterEl,window.__hkTr(A)),bA("h2","",this.chapterEl,window.__hkTr(I)),',
        'Wm_chapter'
    )
    js = replace_once(
        js,
        'thought(A){A&&(this.thoughtEl.textContent=A),this.thoughtEl.classList.toggle("show",!!A)}toast(A){const I=bA("div","toast",this.root,A);',
        'thought(A){A&&(this.thoughtEl.textContent=window.__hkTr(A)),this.thoughtEl.classList.toggle("show",!!A)}toast(A){const I=bA("div","toast",this.root,window.__hkTr(A));',
        'Wm_thought_toast'
    )
    js = replace_once(
        js,
        'cctv(A){this.cctvEl.innerHTML="",this.cctvEl.classList.toggle("hidden",!A),A&&(bA("div","tag",this.cctvEl,A),bA("div","rec",this.cctvEl,"● REC"))}',
        'cctv(A){this.cctvEl.innerHTML="",this.cctvEl.classList.toggle("hidden",!A),A&&(bA("div","tag",this.cctvEl,window.__hkTr(A)),bA("div","rec",this.cctvEl,"● REC"))}',
        'Wm_cctv'
    )
    js = replace_once(
        js,
        'openModal(A,{onClose:I,closable:C=!0,hint:i="E / Esc — закрыть"}={}){const B=bA("div","overlay",this.root);B.appendChild(A),C&&i&&bA("div","close-hint",B,i),',
        'openModal(A,{onClose:I,closable:C=!0,hint:i="E / Esc — закрыть"}={}){const B=bA("div","overlay",this.root);B.appendChild(A),C&&i&&bA("div","close-hint",B,window.__hkTr(i)),',
        'Wm_openModal'
    )
    js = replace_once(
        js,
        'note(A,I){const C=bA("div","paper",null,A);return I&&bA("span","sign",C,I),new Promise(i=>this.openModal(C,{onClose:i}))}',
        'note(A,I){const C=bA("div","paper",null,window.__hkTr(A));return I&&bA("span","sign",C,window.__hkTr(I)),new Promise(i=>this.openModal(C,{onClose:i}))}',
        'Wm_note'
    )
    js = replace_once(
        js,
        'keypad(A,I){const C=bA("div","keypad");bA("h3","",C,I);',
        'keypad(A,I){const C=bA("div","keypad");bA("h3","",C,window.__hkTr(I));',
        'Wm_keypad_title'
    )
    js = replace_once(
        js,
        'const o=bA("button","btn",C,"Открыть");',
        'const o=bA("button","btn",C,window.__hkTr("Открыть"));',
        'Wm_keypad_btn'
    )

    # --- 3.7 TV static e5 throttle optimization ---
    js = replace_once(
        js,
        'let Q=!0,t=0;const e=g.engine.onUpdate(E=>{if(!(!Q||E<=0)){t+=E,C.fillStyle="#0d0a14",C.fillRect(0,0,256,192);for(let s=0;s<700;s++){const a=Math.random()*120;C.fillStyle=`rgb(${a},${a},${a+20})`,C.fillRect(Math.random()*256,Math.random()*192,2+Math.random()*5,1)}',
        'let Q=!0,t=0,acc=1;const e=g.engine.onUpdate(E=>{if(!(!Q||E<=0)){t+=E,acc+=E;if(acc<.045)return;acc=0,C.fillStyle="#0d0a14",C.fillRect(0,0,256,192);for(let s=0;s<280;s++){const a=Math.random()*120;C.fillStyle=`rgb(${a},${a},${a+20})`,C.fillRect(Math.random()*256,Math.random()*192,3+Math.random()*7,1.5)}',
        'opt_e5_tv_static'
    )

    # --- 3.8 Procedural texture helpers in p1 (SY, pY, fY, MY, wA redraw + lower anisotropy) ---
    js = replace_once(
        js,
        'function SY(g,A,I,C,i){const B=String(i.text??"ЗВЁЗДНЫЙ САД").toUpperCase(),',
        'function SY(g,A,I,C,i){const B=window.__hkTr(String(i.text??"ЗВЁЗДНЫЙ САД")).toUpperCase(),',
        'tr_SY'
    )
    js = replace_once(
        js,
        'function pY(g,A,I,C,i){const B=Array.isArray(i.lines)?i.lines.map(String):yY;',
        'function pY(g,A,I,C,i){const B=(Array.isArray(i.lines)?i.lines.map(String):yY).map(window.__hkTr);',
        'tr_pY'
    )
    js = replace_once(
        js,
        'function fY(g,A,I,C,i){const B=String(i.text??"ИГРУШКИ"),',
        'function fY(g,A,I,C,i){const B=window.__hkTr(String(i.text??"ИГРУШКИ")),',
        'tr_fY'
    )
    js = replace_once(
        js,
        'function MY(g,A,I,C,i){const B=String(i.text??"Не забудь полить цветы!"),',
        'function MY(g,A,I,C,i){const B=window.__hkTr(String(i.text??"Не забудь полить цветы!")),',
        'tr_MY'
    )
    js = replace_once(
        js,
        'function KY(g,A){const I=A||{},C=Object.hasOwn(cw,g)?cw[g]:null;if(!C)throw new Error(`textures: неизвестная текстура «${g}»`);const i=LM(g,I);let B=qp.get(i);if(!B){const[o,Q]=C.size;B=GB(o,Q);const t=B.getContext("2d");t.save();const e=C.draw(t,o,Q,Y0(I.seed===void 0?g:`${g}#${I.seed}`),I);if(t.restore(),typeof e=="function"){const E=e();E.shade&&a5(t,o,Q,E,C.tile||C.meters,!!C.tile,E.shade),lw.set(i,E)}qp.set(i,B)}return B}function wA(g,A={}){const I=LM(g,A||{});let C=Lp.get(I);if(C)return C;C=new $g(KY(g,A)),C.name=g,C.colorSpace=jI,C.anisotropy=8;const{tile:i,meters:B}=cw[g];i?(C.anisotropy=16,C.wrapS=C.wrapT=Ii,C.repeat.set(1/i[0],1/i[1])):(C.wrapS=C.wrapT=Io,C.repeat.set(1,1));const o=lw.get(I);return o&&(c5(C,o,i||B,!!i),lw.delete(I)),Lp.set(I,C),C}',
        'function KY(g,A){const I=A||{},C=Object.hasOwn(cw,g)?cw[g]:null;if(!C)throw new Error(`textures: неизвестная текстура «${g}»`);const i=LM(g,I);let B=qp.get(i);if(!B){const[o,Q]=C.size;B=GB(o,Q);const t=B.getContext("2d");window.__hkUsedCyr=!1;t.save();const e=C.draw(t,o,Q,Y0(I.seed===void 0?g:`${g}#${I.seed}`),I);if(t.restore(),typeof e=="function"){const E=e();E.shade&&a5(t,o,Q,E,C.tile||C.meters,!!C.tile,E.shade),lw.set(i,E)}if(window.__hkUsedCyr){B._hkRedraw=()=>{t.clearRect(0,0,o,Q),t.save(),C.draw(t,o,Q,Y0(I.seed===void 0?g:`${g}#${I.seed}`),I),t.restore()}}qp.set(i,B)}return B}function wA(g,A={}){const I=LM(g,A||{});let C=Lp.get(I);if(C)return C;const cv=KY(g,A);C=new $g(cv),C.name=g,C.colorSpace=jI,C.anisotropy=8;if(cv._hkRedraw){const rf=cv._hkRedraw;window.__hkTexRedraws.push(()=>{rf(),C.needsUpdate=!0})}const{tile:i,meters:B}=cw[g];i?(C.anisotropy=16,C.wrapS=C.wrapT=Ii,C.repeat.set(1/i[0],1/i[1])):(C.wrapS=C.wrapT=Io,C.repeat.set(1,1));const o=lw.get(I);return o&&(c5(C,o,i||B,!!i),lw.delete(I)),Lp.set(I,C),C}',
        'wA_redraw_and_aniso'
    )

    # --- 3.9 Inventory NY & FY localization ---
    js = replace_once(
        js,
        'for(const t of(LE[g].note||"").split(`\n`))C.fillText(t,34,i,450),i+=44;',
        'for(const t of window.__hkTr(LE[g].note||"").split(`\n`))C.fillText(t,34,i,450),i+=44;',
        'NY_3d_note_tr'
    )
    js = replace_once(
        js,
        'const C=bA("div","inventory"),i=bA("div","",C);bA("h3","",i,"Вещи");const B=bA("div","inv-list",i),o=bA("div","inv-view",C),Q=bA("canvas","",o),t=bA("div","inv-desc",o,this.items.length?"":"Пока в карманах пусто.")',
        'const C=bA("div","inventory"),i=bA("div","",C);bA("h3","",i,window.__hkTr("Вещи"));const B=bA("div","inv-list",i),o=bA("div","inv-view",C),Q=bA("canvas","",o),t=bA("div","inv-desc",o,this.items.length?"":window.__hkTr("Пока в карманах пусто."))',
        'FY_title_empty_tr'
    )
    js = replace_once(
        js,
        't.textContent=LE[k].desc+(LE[k].note?" (Крути мышью, чтобы прочитать.)":""),[...B.children].forEach(f=>f.classList.toggle("sel",f===G)),I.audio.ui.play("ui_click")};this.items.forEach(k=>{const G=bA("button","inv-item",B,LE[k].name);',
        't.textContent=window.__hkTr(LE[k].desc)+(LE[k].note?window.__hkTr(" (Крути мышью, чтобы прочитать.)"):""),[...B.children].forEach(f=>f.classList.toggle("sel",f===G)),I.audio.ui.play("ui_click")};this.items.forEach(k=>{const G=bA("button","inv-item",B,window.__hkTr(LE[k].name));',
        'FY_items_tr'
    )

    # --- 3.10 VN mode localization (zp mark tokens, vn-name, vn-next, K display) ---
    js = replace_once(
        js,
        'function zp(g){return g.replace(/(ИМЯ ИГРОКА|ПОГОДА|ИГРОК|ПЕРЕМЕННАЯ НЕ ЗАДАНА)/g,"<mark>$1</mark>").replace(/(Здесь должна быть анимация чая\\.|Прогулка пока не сделана\\.)/g,"<mark>$1</mark>")}',
        'function zp(g){return g.replace(/(ИМЯ ИГРОКА|ПОГОДА|ИГРОК|ПЕРЕМЕННАЯ НЕ ЗАДАНА|PLAYER NAME|WEATHER|PLAYER|VARIABLE UNDEFINED)/g,"<mark>$1</mark>").replace(/(Здесь должна быть анимация чая\\.|Прогулка пока не сделана\\.|Tea animation goes here\\.|Walking is not implemented yet\\.)/g,"<mark>$1</mark>")}',
        'VN_zp_tokens'
    )
    js = replace_once(
        js,
        'bA("div","vn-name",e,"Харуко");const E=bA("div","vn-text",e),s=bA("div","vn-next",e,"▼ пробел")',
        'bA("div","vn-name",e,window.__hkTr("Харуко"));const E=bA("div","vn-text",e),s=bA("div","vn-next",e,window.__hkTr("▼ пробел"))',
        'VN_name_next_tr'
    )
    js = replace_once(
        js,
        'l=async(v,V,{glitch:O=!1}={})=>{const[W]=Qa[v],K=ta(W);',
        'l=async(v,V,{glitch:O=!1}={})=>{const[W]=Qa[v],K=window.__hkTr(ta(W));',
        'VN_line_tr'
    )

    # --- 3.11 Icons Oq (add native globe icon) + Brand _q + Menus Wq (full i18n + styled RU/EN pill + Graphics FPS options + Language tab) ---
    js = replace_once(
        js,
        'phones:`<g ${Qe}><path d="M4 15v-3a8 8 0 0116 0v3"/><rect x="4" y="13.500" width="4" height="6.500" rx="1.800"/><rect x="16" y="13.500" width="4" height="6.500" rx="1.800"/></g>`}',
        'phones:`<g ${Qe}><path d="M4 15v-3a8 8 0 0116 0v3"/><rect x="4" y="13.500" width="4" height="6.500" rx="1.800"/><rect x="16" y="13.500" width="4" height="6.500" rx="1.800"/></g>`,globe:`<g ${Qe}><circle cx="12" cy="12" r="8.5"/><path d="M3.8 9.2h16.4M3.8 14.8h16.4M12 3.5c2.6 2.4 3.8 5.3 3.8 8.5s-1.2 6.1-3.8 8.5c-2.6-2.4-3.8-5.3-3.8-8.5s1.2-6.1 3.8-8.5z"/></g>`}',
        'add_globe_icon'
    )

    js = replace_once(
        js,
        '''function _q(g){const A=bA("div","brand",g);A.innerHTML=`
    <div class="brand-kicker">сборка 53</div>
    <h1 class="brand-title" aria-label="Харуко ждёт">
      <span class="brand-name" data-text="Харуко">Харуко</span>
      <span class="brand-second">
        <span class="brand-word" data-text="ждёт">ждёт</span><span class="brand-dots"><b></b><b></b><b></b></span>
      </span>
    </h1>
    <svg class="brand-thread" viewBox="0 0 440 56" aria-hidden="true">
      <path class="thread" pathLength="1" d="M2 30C48 14 92 42 142 31S232 12 268 28c22 10 44 15 58 6 12-8 5-24-6-19-7 3-6 12 0 17-6-12 8-26 18-17 11 11-5 28-20 36 8-12 22-20 42-21 22-1 40 7 66 1"/>
      <path class="knot" d="M321 33c-9-6-13-10-13-15 0-7 10-8 13-1 3-7 13-6 13 1 0 5-4 9-13 15z"/>
    </svg>
    <p class="brand-sub">психологическая история от первого лица</p>`;const I=A.querySelector(".brand-word"),C=i=>{I.textContent=i,I.dataset.text=i};return{glitch(i){C(i),A.classList.add("glitching")},restore(){C("ждёт"),A.classList.remove("glitching")}}}''',
        '''function _q(g){const T=window.__hkTr,A=bA("div","brand",g);A.innerHTML=`
    <div class="brand-kicker">${T("сборка 53")}</div>
    <h1 class="brand-title" aria-label="${T("Харуко ждёт")}">
      <span class="brand-name" data-text="${T("Харуко")}">${T("Харуко")}</span>
      <span class="brand-second">
        <span class="brand-word" data-text="${T("ждёт")}">${T("ждёт")}</span><span class="brand-dots"><b></b><b></b><b></b></span>
      </span>
    </h1>
    <svg class="brand-thread" viewBox="0 0 440 56" aria-hidden="true">
      <path class="thread" pathLength="1" d="M2 30C48 14 92 42 142 31S232 12 268 28c22 10 44 15 58 6 12-8 5-24-6-19-7 3-6 12 0 17-6-12 8-26 18-17 11 11-5 28-20 36 8-12 22-20 42-21 22-1 40 7 66 1"/>
      <path class="knot" d="M321 33c-9-6-13-10-13-15 0-7 10-8 13-1 3-7 13-6 13 1 0 5-4 9-13 15z"/>
    </svg>
    <p class="brand-sub">${T("психологическая история от первого лица")}</p>`;const I=A.querySelector(".brand-word"),C=i=>{const t=T(i);I.textContent=t,I.dataset.text=t};return{glitch(i){C(i),A.classList.add("glitching")},restore(){C("ждёт"),A.classList.remove("glitching")}}}''',
        'brand_tr'
    )

    js = replace_once(
        js,
        'Cf=g=>QQ.find(A=>A.id===g)?.title||"";',
        'Cf=g=>window.__hkTr(QQ.find(A=>A.id===g)?.title||"");',
        'Cf_chapter_title_tr'
    )

    # Full class Wq replacement with native RU/EN language badge in Main & Pause menus, Graphics FPS controls, Language tab in Settings, and full localization
    old_wq_start = js.find('class Wq{')
    old_wq_end = js.find('let F;const cg=new Array(128)')
    assert old_wq_start > 0 and old_wq_end > old_wq_start
    old_wq = js[old_wq_start:old_wq_end]

    new_wq = '''class Wq{constructor(A){this.game=A,this.mainEl=null,this.pauseEl=null}sound(A,I){this.game.audio.ui.play(A,I?{volume:I}:void 0)}listNav(A,I,C){return Af(A,{isActive:I,initial:C,onSelect:(i,B)=>{B&&(this.sound("ui_hover",.7),i.enter?.())},onLeave:i=>i.leave?.(),onActivate:i=>{this.sound("ui_click"),i.action?.()}})}addLangPill(A){const I=this.game,C=bA("div","menu-lang",A);C.innerHTML=he("globe");const i=bA("div","seg",C);i.setAttribute("role","radiogroup"),i.setAttribute("aria-label",window.__hkTr("Язык"));for(const[B,o]of[["ru","RU"],["en","EN"]]){const Q=bA("button","",i,o);Q.type="button",Q.setAttribute("role","radio");const t=(I.data.settings.lang||"ru")===B;Q.classList.toggle("on",t),Q.setAttribute("aria-checked",String(t)),Q.onmouseenter=()=>{(I.data.settings.lang||"ru")!==B&&this.sound("ui_hover",.4)},Q.onclick=()=>{if((I.data.settings.lang||"ru")===B)return;this.sound("ui_click"),I.setLanguage(B)}}}showMain(){const A=this.game,T=window.__hkTr;this.removeMain();const I=A.data,C=bA("div","menu",A.ui.root);this.mainEl=C,I.endings.includes("stay")&&C.classList.add("haunted"),bA("div","menu-blur",C),bA("div","menu-scrim",C),Zq(C),this.addLangPill(C);const i=bA("div","menu-side",C);this.brand=_q(i);const B=bA("nav","menu-list",i);B.setAttribute("aria-label",T("Главное меню"));const o=!!I.checkpoint,Q=QQ.filter(n=>n.id==="prologue"||I.chapters.includes(n.id)).length,t=()=>jB(B,T("Новая игра"),{sub:T(o?"начать заново с пролога":"пролог — четвёртая ночь без сна"),primary:!o,action:()=>A.newGame(),enter:()=>A.menuReact("new")}),e=()=>jB(B,T("Продолжить"),{sub:o?Cf(I.checkpoint.chapter):T("сохранений пока нет"),disabled:!o,primary:o,action:()=>A.continueGame()});o?(e(),t()):(t(),e()),jB(B,T("Выбор главы"),{sub:T(`открыто ${Q} из ${QQ.length}`),action:()=>this.showChapters()}),jB(B,T("Настройки"),{sub:T("графика, звук, управление"),action:()=>this.showSettings()}),jB(B,T("Авторы"),{sub:T("кто всё это сделал"),action:()=>this.showCredits()}),this.quitItem=jB(B,T("Выйти"),{sub:T("она будет ждать"),action:()=>this.tryQuit(),enter:()=>A.menuReact("exit"),leave:()=>A.menuReact("calm")});const E=bA("div","menu-foot",C),s=bA("div","menu-hints",E);ho(s,["↑","↓"],T("выбрать")),ho(s,["Enter"],T("открыть"));const a=bA("div","menu-meta",E);if(I.endings.length){const n=bA("div","menu-endings",a);bA("span","",n,T("Концовки"));for(const[r,l]of Object.entries(gf)){const h=I.endings.includes(r),c=bA("i",h?"got":"",n);c.innerHTML=he("heart"),c.title=h?T(l):T("ещё не найдена")}}else bA("div","menu-phones",a).innerHTML=he("phones")+`<span>${T("Лучше играть в наушниках")}</span>`;bA("div","menu-version",a,T(jq)),this.mainOff=this.listNav(B,()=>!A.ui.modalStack.length&&!A.ui.root.querySelector(".credits"),B.querySelector(".mi.primary"))}removeMain(){this.mainOff?.(),this.mainOff=null,clearTimeout(this.glitchTimer),this.mainEl?.remove(),this.mainEl=null,this.brand=null}hideMain(){this.removeMain(),this.game.menuStage?.exit?.()}glitch(A=.2){const I=this.mainEl,T=window.__hkTr;if(!I||!this.brand)return;const C=["следит","видит","здесь"],i=C[Math.floor(Math.random()*C.length)];this.brand.glitch(i),I.classList.add("glitching"),this.quitItem&&(this.quitItem.labelEl.textContent=T("Останься")),clearTimeout(this.glitchTimer),this.glitchTimer=setTimeout(()=>{I.classList.remove("glitching"),this.brand?.restore(),this.quitItem&&(this.quitItem.labelEl.textContent=T("Выйти"))},A*1e3+60)}tryQuit(){window.close(),this.game.ui.toast("Просто закрой вкладку… Харуко будет ждать.")}panel(A,{kicker:I,title:C},i,B){const o=this.game,T=window.__hkTr,Q=bA("div",`sheet sheet-${A}`);Q.setAttribute("role","dialog"),Q.setAttribute("aria-label",T(C));const t=bA("header","sheet-head",Q),e=bA("div","",t);bA("small","",e,T(I)),bA("h3","",e,T(C));const E=bA("button","sheet-x",t);E.type="button",E.innerHTML=he("cross"),E.setAttribute("aria-label",T("Закрыть"));const s=bA("div","sheet-body",Q),a=bA("footer","sheet-foot",Q),n=bA("div","sheet-hints",a),r=bA("div","sheet-actions",a),l=bA("button","btn",r,T("Назад"));l.type="button";const h=this.mainEl||this.pauseEl;h?.classList.add("dimmed");const c=[];let D=!1,w;const S=d=>{d.code!=="Escape"||!o.ui.paused||o.ui.modalStack.at(-1)!==w||(d.preventDefault(),d.stopPropagation(),w.close())};return addEventListener("keydown",S,!0),w=o.ui.openModal(Q,{hint:"",onClose:()=>{removeEventListener("keydown",S,!0);for(const d of c)d();h?.classList.remove("dimmed"),D||this.sound("ui_back"),B?.()}}),w.overlay.classList.add("sheet-overlay"),o.ui.paused&&w.overlay.classList.add("over-pause"),l.onclick=E.onclick=()=>w.close(),i({body:s,hints:n,actions:r,cleanup:d=>c.push(d),isTop:()=>o.ui.modalStack.at(-1)===w,close:d=>{D=d,w.close()}}),w}showChapters(){const A=this.game,T=window.__hkTr;this.panel("chapters",{kicker:"от пролога до последнего сохранения",title:"Выбор главы"},({body:I,hints:C,cleanup:i,isTop:B,close:o})=>{const Q=bA("div","cards",I),t=A.data.checkpoint?.chapter;QQ.forEach((e,E)=>{const s=e.id==="prologue"||A.data.chapters.includes(e.id),a=bA("button","card"+(e.id===t?" current":""),Q);a.type="button",a.disabled=!s,a.style.setProperty("--i",E);const n=bA("span",`card-art art-${e.id}`,a);n.innerHTML=Pq(s?e.id:"lock"),bA("span","card-num",n,String(E).padStart(2,"0")),e.id===t&&bA("span","card-badge",n,T("вы здесь"));const r=bA("span","card-text",a),[l,...h]=T(e.title).split(". ");bA("span","card-kicker",r,s?l:E?T(`Глава ${E}`):l),bA("span","card-title",r,s?h.join(". "):T("Ещё закрыто")),bA("span","card-about",r,s?T(e.about):T("Пройдите дальше, чтобы открыть")),a.action=()=>{o(!0),A.startChapter(e.id)}}),ho(C,["←","→","↑","↓"],T("выбрать")),ho(C,["Enter"],T("начать")),ho(C,["Esc"],T("назад")),i(Af(Q,{selector:".card",columns:4,isActive:B,initial:Q.querySelector(".card.current")||Q.querySelector(".card"),onSelect:(e,E)=>{E&&this.sound("ui_hover",.6)},onActivate:e=>{this.sound("ui_confirm"),e.action()}}))})}showSettings(A="graphics"){const I=this.game,C=I.data.settings,T=window.__hkTr;let modalRef=null;modalRef=this.panel("settings",{kicker:"сделать удобно",title:"Настройки"},({body:i,hints:B,actions:o,cleanup:Q,isTop:t,close:closePanel})=>{const e=bA("div","tabs",i);e.setAttribute("role","tablist");const E=bA("div","tab-page",i);E.setAttribute("role","tabpanel");const s=()=>I.applySettings(),a=(k,G)=>{const f=bA("div","set",E);f.style.setProperty("--i",E.children.length-1);const M=bA("div","set-name",f);return bA("span","",M,T(k)),G&&bA("small","",M,T(G)),f},n=(k,G,f,M,N,U,J)=>{const L=a(k,J),vT=bA("div","slider",L),v=bA("input","ctl",vT);Object.assign(v,{type:"range",min:f,max:M,step:N,value:C[G]}),v.setAttribute("aria-label",T(k));const V=bA("output","",vT,U(C[G])),O=()=>v.style.setProperty("--p",(v.value-f)/(M-f)*100+"%");O(),v.oninput=()=>{C[G]=Number(v.value),V.textContent=U(C[G]),O(),s()}},r=(k,G,f,M)=>{const N=a(k,f),U=bA("div","switch-wrap",N),J=bA("span","switch-state",U),L=bA("button","switch ctl",U);L.type="button",L.setAttribute("role","switch"),L.setAttribute("aria-label",T(k)),bA("i","",L);const vT=()=>{L.setAttribute("aria-checked",String(!!C[G])),J.textContent=T(C[G]?"Вкл":"Выкл")};vT(),L.set=v=>{C[G]!==v&&(C[G]=v,vT(),this.sound("ui_click"),s(),M?.())},L.onclick=()=>L.set(!C[G])},l=(k,G,f,M,N)=>{const U=a(k,M),J=bA("div","seg ctl",U);J.tabIndex=0,J.setAttribute("role","radiogroup"),J.setAttribute("aria-label",T(k));const L=f.map(([v,V])=>{const O=bA("button","",J,T(V));return O.type="button",O.tabIndex=-1,O.setAttribute("role","radio"),O.onclick=()=>J.set(v),O}),vT=()=>L.forEach((v,V)=>{const O=f[V][0]===C[G];v.classList.toggle("on",O),v.setAttribute("aria-checked",String(O))});vT(),J.set=v=>{C[G]=v,vT(),this.sound("ui_click"),s(),N?.()},J.step=v=>{const V=f.findIndex(([W])=>W===C[G]),O=Math.min(f.length-1,Math.max(0,V+v));O!==V&&J.set(f[O][0])}},h=k=>Math.round(k*100)+"%",c={graphics:["Графика","monitor",()=>{l("Качество","quality",Object.entries(YE).map(([k,G])=>[k,G.label]),"чёткость картинки и теней"),n("Масштаб рендера","renderScale",.5,1,.05,h,"ниже — заметно выше FPS"),r("Тени","shadows"),r("Контуры","outlines","тонкая аниме-обводка"),r("Постэффекты","postfx","свечение, зерно, искажения"),r("Мягкие тени в углах","ssao","отключите, если игра тормозит"),r("Счётчик FPS","showFps","показывать частоту кадров")}],controls:["Управление","mouse",()=>{n("Чувствительность мыши","sensitivity",.2,2.5,.05,G=>G.toFixed(2)),n("Угол обзора","fov",55,95,1,G=>G+"°"),r("Покачивание камеры","headBob","лучше выключить, если укачивает"),r("Инверсия по вертикали","invertY");const k=bA("div","keymap",E);for(const[G,f]of[["W A S D","ходить"],["Shift","быстрее"],["E / клик","взаимодействие"],["C","присесть"],["Q / R","выглянуть"],["Tab","вещи"],["Esc","пауза"],["Пробел","дальше"]]){const M=bA("div","",k);bA("kbd","",M,T(G)),bA("span","",M,T(f))}}],sound:["Звук","speaker",()=>{n("Общая громкость","master",0,1,.02,h),n("Голос Харуко","voice",0,1.4,.02,h),n("Эффекты","sfx",0,1.2,.02,h),n("Атмосфера","ambience",0,1.2,.02,h),n("Музыка","music",0,1.2,.02,h);const rawS=I.audio.voiceStatus,G=rawS.startsWith("озвучка загружена")?"ok":rawS.startsWith("озвучено")?"part":"off",k=window.__hkLang==="en"?T(rawS):rawS.replace(/(\\d+) реплик(?=\\))/,(N,U)=>`${U} ${{one:"реплика",few:"реплики"}[new Intl.PluralRules("ru").select(Number(U))]||"реплик"}`),f=bA("div","voice-card "+G,E);bA("div","voice-icon",f).innerHTML=he("wave");const M=bA("div","",f);bA("b","",M,T("Голос Fish Audio · «Reze»")),bA("span","",M,k[0].toUpperCase()+k.slice(1)+T(". Реплики записаны заранее, интернет для игры не нужен.")),bA("i","voice-dot",f)}],subtitles:["Субтитры","subs",()=>{const k=()=>{G.style.fontSize=C.subSize+"px",G.classList.toggle("off",!C.subtitles),f.textContent=T(C.subtitles?"Ой, ты наконец пришёл…":"субтитры выключены")};r("Субтитры","subtitles","",()=>k()),l("Размер текста","subSize",[[18,"Мелкий"],[22,"Обычный"],[28,"Крупный"]],"",()=>k());const G=bA("div","sub-demo",E);bA("em","",G,T("Харуко"));const f=bA("span","",G);k()}],language:["Язык","globe",()=>{l("Язык игры","lang",[["ru","Русский"],["en","English"]],"интерфейс, субтитры и надписи",()=>{I.setLanguage(C.lang,{keepSettingsTab:"language"}),closePanel(!0),this.showSettings("language")});const f=bA("div","voice-card ok",E);bA("div","voice-icon",f).innerHTML=he("globe");const M=bA("div","",f);bA("b","",M,T("Локализация текста")),bA("span","",M,T("Интерфейс, субтитры, записки и надписи переведены на английский. Озвучка Харуко остаётся на языке оригинала (RU).")),bA("i","voice-dot",f)}]};let D=c[A]?A:"graphics";const w={},S=k=>{D=k;for(const[G,f]of Object.entries(w))f.classList.toggle("on",G===k),f.setAttribute("aria-selected",String(G===k));E.textContent="",c[k][2]()};for(const[k,[G,f]]of Object.entries(c)){const M=bA("button","tab",e);M.type="button",M.setAttribute("role","tab"),M.dataset.tab=k,M.innerHTML=he(f),bA("span","",M,T(G)),M.onclick=()=>{D!==k&&(this.sound("ui_click"),S(k)),M.focus()},M.onmouseenter=()=>{D!==k&&this.sound("ui_hover",.4)},w[k]=M}S(D);const d=bA("button","btn ghost",o,T("По умолчанию"));d.type="button",o.prepend(d),d.onclick=()=>{const keepLang=C.lang||"ru";Object.assign(C,Qw,{lang:keepLang}),this.sound("ui_confirm"),s(),S(D)},ho(B,["↑","↓"],T("выбрать")),ho(B,["←","→"],T("изменить")),ho(B,["Esc"],T("назад"));const y=k=>{if(!t()||!["ArrowUp","ArrowDown","ArrowLeft","ArrowRight","Enter","Space"].includes(k.code))return;const G=document.activeElement,f=G?.classList.contains("tab"),M=[...E.querySelectorAll(".ctl")],N=M.indexOf(G),U=k.code==="ArrowDown"?1:k.code==="ArrowUp"?-1:0,J=k.code==="ArrowRight"?1:k.code==="ArrowLeft"?-1:0;if(f)if(k.preventDefault(),U){const L=Object.keys(c),vT=L[(L.indexOf(D)+U+L.length)%L.length];this.sound("ui_hover",.6),S(vT),w[vT].focus()}else(J>0||!J)&&M[0]?.focus();else N>=0?U?(k.preventDefault(),this.sound("ui_hover",.4),U<0&&N===0?w[D].focus():M[Math.min(M.length-1,N+U)].focus()):J&&G.classList.contains("switch")?(k.preventDefault(),G.set(J>0)):J&&G.classList.contains("seg")?(k.preventDefault(),G.step(J)):!J&&G.classList.contains("switch")&&(k.preventDefault(),G.click()):(U||J)&&(k.preventDefault(),w[D].focus())};addEventListener("keydown",y),Q(()=>{removeEventListener("keydown",y),I.persist()}),w[D].focus({preventScroll:!0})})}showPause(){const A=this.game,T=window.__hkTr;this.hidePause();const I=bA("div","pause",A.ui.root);this.pauseEl=I,this.addLangPill(I);const C=bA("div","pause-side",I),i=bA("div","pause-head",C);bA("small","",i,Cf(A.story?.chapter)||T("Харуко ждёт")),bA("h3","",i,T("Пауза"));const B=bA("nav","menu-list",C);B.setAttribute("aria-label",T("Пауза")),jB(B,T("Продолжить"),{primary:!0,sub:T("вернуться в квартиру"),action:()=>A.setPaused(!1)}),jB(B,T("Настройки"),{sub:T("графика, звук, управление"),action:()=>this.showSettings()}),jB(B,T("С контрольной точки"),{sub:T("начало текущей главы"),disabled:!A.data.checkpoint,action:()=>A.continueGame()}),A.story?.flags.has("exitTaken")?(jB(B,T("Остаться ♡"),{sub:T("кнопка «Выйти в меню» куда-то делась"),action:()=>A.setPaused(!1)}).classList.add("eerie"),jB(B,T("в меню…"),{action:()=>A.toMenu()}).classList.add("faint")):jB(B,T("Выйти в меню"),{sub:T("прогресс сохранён на контрольной точке"),action:()=>A.toMenu()});const o=bA("aside","pause-card",I);A.ui.currentObjective&&(bA("small","",o,T("Сейчас")),bA("p","",o,A.ui.currentObjective)),bA("small","",o,T("Управление"));const Q=bA("div","pause-keys",o);for(const[E,s]of[["WASD","ходить"],["Shift","быстрее"],["E","взаимодействие"],["C","присесть"],["Q R","выглянуть"],["Tab","вещи"]])bA("kbd","",Q,E),bA("span","",Q,T(s));const t=bA("div","menu-foot",I),e=bA("div","menu-hints",t);ho(e,["↑","↓"],T("выбрать")),ho(e,["Enter"],T("открыть")),ho(e,["Esc"],T("продолжить")),this.pauseOff=this.listNav(B,()=>!A.ui.modalStack.length,B.querySelector(".mi.primary"))}hidePause(){this.pauseOff?.(),this.pauseOff=null,this.pauseEl?.remove(),this.pauseEl=null}showCredits(){const A=this.mainEl;A?.classList.add("dimmed","for-credits"),this.credits({fromMenu:!0}).then(()=>A?.classList.remove("dimmed","for-credits"))}credits({fromMenu:A=!1,ending:I=null,glitch:C=!1}={}){const i=this.game,T=window.__hkTr;return new Promise(B=>{const o=bA("div","credits"+(A?" dim":"")+(C?" haunted":""),i.ui.root),Q=bA("div","credits-view",o),t=bA("div","roll",Q),e=(S,...d)=>`<section><h4>${T(S)}</h4>${d.map(y=>`<p>${y}</p>`).join("")}</section>`;t.innerHTML=`
        <header>
          <h2>${T(C?"Харуко не отпускает":"Харуко ждёт")}</h2>
          ${I?`<p class="ending">${T(`Концовка «${gf[I]}»`)}</p>`:`<p class="ending">${T("психологическая история от первого лица")}</p>`}
        </header>
        ${e("Идея и героиня",T("Модель Харуко — автор проекта"))}
        ${e("Игра",T("Сценарий, локации, анимация и код"),T("созданы вместе с Claude (Anthropic)"))}
        ${e("Голос Харуко",T("Синтез речи Fish Audio, голос «Reze»"))}
        ${e("Технологии","Three.js · WebGL 2 · Rapier · Web Audio · Vite",`<small>${T("Все комнаты, текстуры, звуки и музыка созданы кодом.")}</small>`)}
        ${e("Шрифты","Nunito · Comfortaa · Neucha · Rubik Glitch · Press Start 2P",`<small>${T("лицензия SIL OFL")}</small>`)}
        ${e("Вдохновение",T("Жанр, прославленный игрой MiSide."),T("Эта история, героиня и комнаты — самостоятельные."))}
        ${e("И отдельно",T("Тем, кто четыре ночи подряд что-то доделывает:"),T("лягте спать. Позвоните кому-нибудь."))}
        <footer>
          <i>${he("heart")}</i>
          <p>${T(I==="stay"?"Ой, ты наконец пришёл…":"Спасибо, что дождались.")}</p>
        </footer>`;const E=bA("button","credits-skip",o);E.type="button",bA("kbd","",E,T("Пробел")),E.append(T(A?" назад":" пропустить"));let s=A?innerHeight*.72:0,a=performance.now(),n=!1,r=A?2.6:0;const l=46,h=()=>{n||(n=!0,removeEventListener("keydown",D),o.remove(),B())},c=performance.now(),D=S=>{["Space","Escape","Enter"].includes(S.code)&&performance.now()-c>900&&h()};addEventListener("keydown",D),E.onclick=()=>{A&&this.sound("ui_back"),h()},o.addEventListener("wheel",S=>{s=Math.max(0,s+S.deltaY*.6)},{passive:!0}),t.style.transform=`translateY(${-s}px)`;const w=S=>{if(n)return;if(!o.isConnected){h();return}const d=Math.max(0,S-a)/1e3;r>0?r-=d:s+=d*l,a=S,t.style.transform=`translateY(${-s}px)`,s>t.offsetHeight+innerHeight+20?h():requestAnimationFrame(w)};requestAnimationFrame(w)})}}'''

    js = js[:old_wq_start] + new_wq + js[old_wq_end:]

    # --- 3.12 Part 2 FPS Optimizations & Wall-Occlusion Fix ---
    # (a0) Exact slab-midplane ray occlusion on Physics (blocks objects behind 10cm walls,
    #      closed 9cm doors, doorway headers, pillars, buried furniture backs like CRT TV, and wall-leaning)
    js = replace_once(
        js,
        'rayBlocked(A,I,C=i=>i.tag==="wall"||i.tag==="door"){const i=new H().subVectors(I,A),B=i.length();if(B<.001)return null;i.divideScalar(B);const o=new He(A,i);let Q=null;const t=new kC,e=new H;for(const E of this.items){const s=E.def;if(!(!s.enabled||!C(s))&&(t.min.copy(s.center).sub(s.half),t.max.copy(s.center).add(s.half),!t.containsPoint(A)&&o.intersectBox(t,e))){const a=e.distanceTo(A);a<B&&(Q===null||a<Q)&&(Q=a)}}return Q}',
        'rayBlocked(A,I,C=i=>i.tag==="wall"||i.tag==="door"){const i=new H().subVectors(I,A),B=i.length();if(B<.001)return null;i.divideScalar(B);const o=new He(A,i);let Q=null;const t=new kC,e=new H;for(const E of this.items){const s=E.def;if(!(!s.enabled||!C(s))&&(t.min.copy(s.center).sub(s.half),t.max.copy(s.center).add(s.half),!t.containsPoint(A)&&o.intersectBox(t,e))){const a=e.distanceTo(A);a<B&&(Q===null||a<Q)&&(Q=a)}}return Q}rayOccluded(A,I,C,i,P){for(const B of this.items){const s=B.def;if(!s.enabled||s===i||s.tag!=="wall"&&s.tag!=="door")continue;let ox=A.x-s.center.x,oy=A.y-s.center.y,oz=A.z-s.center.z,dx=I.x,dy=I.y,dz=I.z,cs=1,sn=0;if(s.rotY){cs=Math.cos(-s.rotY),sn=Math.sin(-s.rotY);const ox2=ox*cs-oz*sn,oz2=ox*sn+oz*cs,dx2=dx*cs-dz*sn,dz2=dx*sn+dz*cs;ox=ox2,oz=oz2,dx=dx2,dz=dz2}let t0=-1e9,t1=1e9;if(Math.abs(dx)<1e-8){if(Math.abs(ox)>s.half.x)continue}else{let a=(-s.half.x-ox)/dx,b=(s.half.x-ox)/dx;if(a>b){const k=a;a=b,b=k}if(a>t0)t0=a;if(b<t1)t1=b;if(t0>t1)continue}if(Math.abs(dy)<1e-8){if(Math.abs(oy)>s.half.y)continue}else{let a=(-s.half.y-oy)/dy,b=(s.half.y-oy)/dy;if(a>b){const k=a;a=b,b=k}if(a>t0)t0=a;if(b<t1)t1=b;if(t0>t1)continue}if(Math.abs(dz)<1e-8){if(Math.abs(oz)>s.half.z)continue}else{let a=(-s.half.z-oz)/dz,b=(s.half.z-oz)/dz;if(a>b){const k=a;a=b,b=k}if(a>t0)t0=a;if(b<t1)t1=b;if(t0>t1)continue}if(t1<=0)continue;const tm=(t0+t1)*.5;if(tm>0&&tm<C-.003)return!0;if(P&&t0>0&&C>t0+.001){let px=P.x-s.center.x,pz=P.z-s.center.z;if(s.rotY){const px2=px*cs-pz*sn,pz2=px*sn+pz*cs;px=px2,pz=pz2}const useX=s.half.x<s.half.z-.01?!0:s.half.z<s.half.x-.01?!1:Math.abs(ox)>=Math.abs(oz);if(useX?ox*px<=0:oz*pz<=0)return!0}}return!1}',
        'fix_physics_ray_occluded'
    )

    # (a1) Add wall colliders for doorway/archway headers in Tg() + tag concrete pillar & corridor alcove walls
    js = replace_once(
        js,
        'kh(g,A,I,G,f,k.top??2.1,e,t,B,o,h),l&&(k.bottom||0)>.02&&(k.bottom,A==="x"?g.collider(I,e/2,k.at,t,e,k.width,0,"glass"):g.collider(k.at,e/2,I,k.width,e,t,0,"glass")),D=f',
        'kh(g,A,I,G,f,k.top??2.1,e,t,B,o,h),l&&e-(k.top??2.1)>.01&&(A==="x"?g.collider(I,((k.top??2.1)+e)/2,k.at,t,e-(k.top??2.1),k.width,0,"wall"):g.collider(k.at,((k.top??2.1)+e)/2,I,k.width,e-(k.top??2.1),t,0,"wall")),l&&(k.bottom||0)>.02&&(k.bottom,A==="x"?g.collider(I,e/2,k.at,t,e,k.width,0,"glass"):g.collider(k.at,e/2,I,k.width,e,t,0,"glass")),D=f',
        'fix_tg_header_wall_colliders'
    )
    js = replace_once(
        js,
        'A.collider(.55,DC/2,.35,.36,DC,.36)',
        'A.collider(.55,DC/2,.35,.36,DC,.36,0,"wall")',
        'fix_basement_pillar_wall_tag'
    )
    js = replace_once(
        js,
        'A.collider(0,1.1,-9.68,1.3,2.2,.1);for(const IA of[-1,1])A.collider(IA*.6,1.1,-9.4,.1,2.2,.6);',
        'A.collider(0,1.1,-9.68,1.3,2.2,.1,0,"wall");for(const IA of[-1,1])A.collider(IA*.6,1.1,-9.4,.1,2.2,.6,0,"wall");',
        'fix_corridor_alcove_wall_tags'
    )

    # (a2) Interaction.pick(): distance pre-check + per-candidate exact wall/door occlusion
    js = replace_once(
        js,
        'pick(){const A=this.game.zone;if(!A)return null;const I=this.game.engine.camera;this.ray.setFromCamera(this.center,I);let C=null;for(const o of A.interactables.values()){if(!o.enabled)continue;let Q=o.object,t=!0;for(;Q;){if(!Q.visible){t=!1;break}Q=Q.parent}if(!t)continue;this.ray.far=o.range;const e=this.ray.intersectObject(o.object,!0);e.length&&(!C||e[0].distance<C.distance)&&(C={entry:o,distance:e[0].distance,point:e[0].point})}const i=this.game.haruko;if(i?.visible&&i.talkable){this.ray.far=2.4;const o=i.hitTest(this.ray.ray);o!==null&&o<=2.4&&(!C||o<C.distance)&&(C={entry:i.entry,distance:o,point:this.ray.ray.at(o,new H)})}if(!C)return null;const B=this.game.physics?.rayBlocked(I.position,C.point,o=>o.tag==="wall"||o.tag==="door"&&!String(C.entry.id).startsWith("door:"));return B!=null&&B<C.distance-.12?null:C.entry}',
        'pick(){const A=this.game.zone;if(!A)return null;const I=this.game.engine.camera;this.ray.setFromCamera(this.center,I);let C=null;const cp=I.position,dr=this.ray.ray.direction,tv=this._tv||(this._tv=new H),ph=this.game.physics;for(const o of A.interactables.values()){if(!o.enabled)continue;let Q=o.object,t=!0;for(;Q;){if(!Q.visible){t=!1;break}Q=Q.parent}if(!t)continue;const mw=o.object.matrixWorld.elements;tv.set(mw[12],mw[13],mw[14]);const md=o.range+3.2;if(cp.distanceToSquared(tv)>md*md)continue;const mx=C?Math.min(o.range,C.distance):o.range;this.ray.far=mx;const e=this.ray.intersectObject(o.object,!0);if(!e.length)continue;const hd=e[0].distance;if(C&&hd>=C.distance)continue;const sd=String(o.id).startsWith("door:")?A.doors.get(o.id.slice(5))?.closedCollider:null;if(ph?.rayOccluded?.(cp,dr,hd,sd,tv))continue;C={entry:o,distance:hd,point:e[0].point}}const i=this.game.haruko;if(i?.visible&&i.talkable){const mx=C?Math.min(2.4,C.distance):2.4;this.ray.far=mx;const o=i.hitTest(this.ray.ray);o!==null&&o<=mx&&(!C||o<C.distance)&&!ph?.rayOccluded?.(cp,dr,o,null,i.group.position)&&(C={entry:i.entry,distance:o,point:this.ray.ray.at(o,new H)})}return C?C.entry:null}',
        'opt_interaction_pick_distance_and_occlusion'
    )

    # (b) Curtain sway: skip expensive CPU computeVertexNormals() + throttle updates
    js = replace_once(
        js,
        'c.userData.sway=(w,S=1)=>{for(let d=0;d<n.count;d++){const y=l[d]*l[d]*S;y!==0&&(n.array[d*3]=r[d*3]+Math.sin(w*.9+e+r[d*3+1]*1.7)*.006*y,n.array[d*3+2]=r[d*3+2]+Math.sin(w*1.35+e+r[d*3]*3.1)*.02*y)}n.needsUpdate=!0,a.computeVertexNormals()};',
        'c.userData.sway=(w,S=1)=>{const sf=(c.userData._sf=(c.userData._sf||0)+1);if(xI.uSkySimple.value>.5?sf%4!==0:sf%2!==0)return;for(let d=0;d<n.count;d++){const y=l[d]*l[d]*S;y!==0&&(n.array[d*3]=r[d*3]+Math.sin(w*.9+e+r[d*3+1]*1.7)*.006*y,n.array[d*3+2]=r[d*3+2]+Math.sin(w*1.35+e+r[d*3]*3.1)*.02*y)}n.needsUpdate=!0};',
        'opt_curtain_sway'
    )

    # (c) Sky shader WL fast mode uniform uSkySimple
    js = replace_once(
        js,
        'uniform float uRimAmt, uCloudAmt, uCirrus, uStars, uMilky, uDisc, uMoon, uContrail, uWeird, uWave, uMountains, uLamps, uGlitch;',
        'uniform float uRimAmt, uCloudAmt, uCirrus, uStars, uMilky, uDisc, uMoon, uContrail, uWeird, uWave, uMountains, uLamps, uGlitch, uSkySimple;',
        'sky_uniform_decl'
    )
    js = replace_once(
        js,
        '''  // ---------- перистые облака и «барашки» на плоскости неба ----------
  float cirrusCover = 0.0;
  if (uCirrus > 0.01 && d.y > 0.02) {
    vec2 p = d.xz / (d.y + 0.16);
    vec2 q = vec2(p.x * 0.8 + p.y * 0.6, p.y * 0.8 - p.x * 0.6);
    float warp = fbm(q * 0.9 + 7.0);
    float c = fbm(q * vec2(0.4, 3.3) + vec2(uTime * 0.004, warp * 0.75));
    float gate = smoothstep(0.4, 0.62, fbm(p * 0.42 + vec2(13.0, 2.0)));
    // тонкие волокна внутри полос, а не мягкие кляксы
    float fibre = smoothstep(0.24, 0.74, fbm(q * vec2(1.5, 15.0) + vec2(0.0, warp * 2.6)));
    float wisps = smoothstep(0.5, 0.86, c) * (0.12 + 1.3 * fibre) * gate;
    float field = smoothstep(0.54, 0.72, fbm(p * 0.55 + vec2(3.1, 9.4)));
    float rip = smoothstep(0.52, 0.84, vnoise(q * vec2(15.0, 24.0) + fbm(q * 5.0) * 1.5)) * (1.0 - smoothstep(0.34, 0.55, d.y));
    float fade = smoothstep(0.04, 0.2, d.y) * (1.0 - smoothstep(0.75, 1.0, d.y) * 0.5);
    fade *= 1.0 - smoothstep(0.6, 2.0, fwidth(p.x * 6.5) + fwidth(p.y * 6.5));
    float a = max(wisps * 0.72, rip * field * 0.6) * fade * uCirrus;
    vec3 cc = mix(uCloudMid, uCloudLight, smoothstep(0.35, 0.8, c));
    cc = mix(cc, uCloudRim, pow(max(cosSun, 0.0), 5.0) * 0.7);
    col = mix(col, cc, clamp(a, 0.0, 0.92));
    cirrusCover = a;
  }''',
        '''  // ---------- перистые облака и «барашки» на плоскости неба ----------
  float cirrusCover = 0.0;
  if (uCirrus > 0.01 && d.y > 0.02) {
    vec2 p = d.xz / (d.y + 0.16);
    vec2 q = vec2(p.x * 0.8 + p.y * 0.6, p.y * 0.8 - p.x * 0.6);
    float fade = smoothstep(0.04, 0.2, d.y) * (1.0 - smoothstep(0.75, 1.0, d.y) * 0.5);
    float c, a;
    if (uSkySimple > 0.5) {
      c = vnoise(q * vec2(0.5, 3.0) + vec2(uTime * 0.004, 0.0)) * 0.65 + vnoise(q * vec2(1.4, 7.5)) * 0.35;
      a = smoothstep(0.52, 0.84, c) * 0.55 * fade * uCirrus;
    } else {
      float warp = fbm(q * 0.9 + 7.0);
      c = fbm(q * vec2(0.4, 3.3) + vec2(uTime * 0.004, warp * 0.75));
      float gate = smoothstep(0.4, 0.62, fbm(p * 0.42 + vec2(13.0, 2.0)));
      float fibre = smoothstep(0.24, 0.74, fbm(q * vec2(1.5, 15.0) + vec2(0.0, warp * 2.6)));
      float wisps = smoothstep(0.5, 0.86, c) * (0.12 + 1.3 * fibre) * gate;
      float field = smoothstep(0.54, 0.72, fbm(p * 0.55 + vec2(3.1, 9.4)));
      float rip = smoothstep(0.52, 0.84, vnoise(q * vec2(15.0, 24.0) + fbm(q * 5.0) * 1.5)) * (1.0 - smoothstep(0.34, 0.55, d.y));
      fade *= 1.0 - smoothstep(0.6, 2.0, fwidth(p.x * 6.5) + fwidth(p.y * 6.5));
      a = max(wisps * 0.72, rip * field * 0.6) * fade * uCirrus;
    }
    vec3 cc = mix(uCloudMid, uCloudLight, smoothstep(0.35, 0.8, c));
    cc = mix(cc, uCloudRim, pow(max(cosSun, 0.0), 5.0) * 0.7);
    col = mix(col, cc, clamp(a, 0.0, 0.92));
    cirrusCover = a;
  }''',
        'opt_sky_cirrus'
    )
    js = replace_once(
        js,
        'function VL(g){return new qg({uniforms:g,vertexShader:jL,fragmentShader:WL,side:ki,depthWrite:!1})}',
        'function VL(g){return g.uSkySimple=xI.uSkySimple,new qg({uniforms:g,vertexShader:jL,fragmentShader:WL,side:ki,depthWrite:!1})}',
        'sky_pass_uSkySimple'
    )

    # (d) Live canvas texture redraw registration for jG, Ha, Oo, nu, oo, Fd, xa, lQ, Mi, _x + KQ/eT/tr split translation
    js = replace_once(
        js,
        'const e=(r,l,h,c)=>{o+l>g&&(o=0,Q+=t+4,t=0),Q+h>A&&console.warn("атлас переполнен: "+r),C.save(),C.translate(o,Q),C.beginPath(),C.rect(0,0,l,h),C.clip(),c(C,l,h),C.restore(),B.set(r,{x:o,y:Q,w:l,h}),o+=l+4,t=Math.max(t,h),i.needsUpdate=!0}',
        'const e=(r,l,h,c)=>{o+l>g&&(o=0,Q+=t+4,t=0),Q+h>A&&console.warn("атлас переполнен: "+r);const ox=o,oy=Q;window.__hkUsedCyr=!1,C.save(),C.translate(ox,oy),C.beginPath(),C.rect(0,0,l,h),C.clip(),c(C,l,h),C.restore();if(window.__hkUsedCyr)window.__hkTexRedraws.push(()=>{C.save(),C.translate(ox,oy),C.beginPath(),C.rect(0,0,l,h),C.clip(),C.clearRect(0,0,l,h),c(C,l,h),C.restore(),i.needsUpdate=!0});B.set(r,{x:ox,y:oy,w:l,h}),o+=l+4,t=Math.max(t,h),i.needsUpdate=!0}',
        'jG_live_redraw'
    )

    for fn_name, ctx_opts in [
        ('Ha', '"2d",{willReadFrequently:!0}'),
        ('Oo', '"2d"'),
        ('nu', '"2d",{willReadFrequently:!0}'),
        ('oo', '"2d"'),
        ('Fd', '"2d"'),
        ('xa', '"2d"'),
        ('lQ', '"2d"'),
        ('Mi', '"2d"'),
    ]:
        old_fn = f'function {fn_name}(g,A,I){{const C=document.createElement("canvas");C.width=g,C.height=A,I(C.getContext({ctx_opts}),g,A);const i=new $g(C);return i.colorSpace=jI,i.anisotropy=8,i}}'
        new_fn = f'function {fn_name}(g,A,I){{const C=document.createElement("canvas");C.width=g,C.height=A;const ct=C.getContext({ctx_opts});window.__hkUsedCyr=!1,I(ct,g,A);const i=new $g(C);i.colorSpace=jI,i.anisotropy=8;if(window.__hkUsedCyr)window.__hkTexRedraws.push(()=>{{ct.save(),ct.clearRect(0,0,g,A),I(ct,g,A),ct.restore(),i.needsUpdate=!0}});return i}}'
        js = replace_once(js, old_fn, new_fn, f'canvas_helper_{fn_name}')

    js = replace_once(
        js,
        'function KQ(g,A,I,C,i,B="#47324a",o="left"){g.fillStyle=B,g.font=`${i}px ${Nb}`,g.textAlign=o,g.textBaseline="alphabetic",A.split(`\n`).forEach((Q,t)=>g.fillText(Q,I,C+t*i*1.1))}',
        'function KQ(g,A,I,C,i,B="#47324a",o="left"){g.fillStyle=B,g.font=`${i}px ${Nb}`,g.textAlign=o,g.textBaseline="alphabetic",window.__hkTr(A).split(`\n`).forEach((Q,t)=>g.fillText(Q,I,C+t*i*1.1))}',
        'tr_KQ_multiline'
    )
    js = replace_once(
        js,
        'function eT(g,A){const I=document.createElement("canvas");I.width=I.height=192;const C=I.getContext("2d");C.fillStyle=A,C.fillRect(0,0,192,192),C.fillStyle="rgba(0,0,0,0.06)",C.fillRect(0,0,192,34),C.fillStyle="#3a2438",C.font="36px \'Neucha\', sans-serif",C.textAlign="center";const i=g.split(`\n`);return i.forEach((B,o)=>C.fillText(B,96,112+(o-(i.length-1)/2)*44)),I}',
        'function eT(g,A){const I=document.createElement("canvas");I.width=I.height=192;const C=I.getContext("2d"),draw=()=>{C.fillStyle=A,C.fillRect(0,0,192,192),C.fillStyle="rgba(0,0,0,0.06)",C.fillRect(0,0,192,34),C.fillStyle="#3a2438",C.font="36px \'Neucha\', sans-serif",C.textAlign="center";const i=window.__hkTr(g).split(`\n`);i.forEach((B,o)=>C.fillText(B,96,112+(o-(i.length-1)/2)*44))};draw(),I._hkRedraw=draw;return I}',
        'tr_eT_multiline'
    )
    js = replace_once(
        js,
        'const n=new $g(eT(t,e));n.colorSpace=jI;',
        'const ec=eT(t,e),n=new $g(ec);n.colorSpace=jI;ec._hkRedraw&&window.__hkTexRedraws.push(()=>{ec._hkRedraw(),n.needsUpdate=!0});',
        'eT_register_redraw'
    )
    js = replace_once(
        js,
        'const E=i.split(`\n`);E.forEach((s,a)=>e.fillText(s,128,80+(a-(E.length-1)/2)*46))',
        'const E=window.__hkTr(i).split(`\n`);E.forEach((s,a)=>e.fillText(s,128,80+(a-(E.length-1)/2)*46))',
        'tr_dreamcore_books'
    )
    js = replace_once(
        js,
        'function _x(g){const A=document.createElement("canvas");A.width=384,A.height=72;const I=A.getContext("2d");I.fillStyle="rgba(8,12,24,.85)",I.fillRect(0,0,384,72),I.strokeStyle="#38e8d0",I.strokeRect(2,2,380,68),I.fillStyle="#c8fff4",I.font="26px monospace",I.textAlign="center",I.fillText(g,192,45);const C=new $g(A);C.colorSpace=jI;',
        'function _x(g){const A=document.createElement("canvas");A.width=384,A.height=72;const I=A.getContext("2d"),draw=()=>{I.clearRect(0,0,384,72),I.fillStyle="rgba(8,12,24,.85)",I.fillRect(0,0,384,72),I.strokeStyle="#38e8d0",I.strokeRect(2,2,380,68),I.fillStyle="#c8fff4",I.font="26px monospace",I.textAlign="center",I.fillText(g,192,45)};window.__hkUsedCyr=!1,draw();const C=new $g(A);C.colorSpace=jI;window.__hkUsedCyr&&window.__hkTexRedraws.push(()=>{draw(),C.needsUpdate=!0});',
        '_x_live_redraw'
    )

    # (e) Mirror Reflector optimization: crisp 512x640, disable redundant 4x MSAA on mirror + bathroom distance/menu/fog culling
    js = replace_once(
        js,
        'E=new Xc(new ug(.66,.82),{textureWidth:512,textureHeight:640,color:14206674,clipBias:.003});e.add(E);',
        'E=new Xc(new ug(.66,.82),{textureWidth:512,textureHeight:640,multisample:0,color:14206674,clipBias:.003});e.add(E);',
        'opt_mirror_creation'
    )
    js = replace_once(
        js,
        'const i=A.objects.mirrorReflector;if(i){const B=i.onBeforeRender;let o=0;i.onBeforeRender=(...Q)=>{o++%2===0&&B.apply(i,Q)}}',
        'const i=A.objects.mirrorReflector;if(i){const B=i.onBeforeRender;let o=0;i.onBeforeRender=(...Q)=>{if(this.menuMode)return;const q=YE[this.engine.quality];if(q&&!q.mirror)return;const cam=Q[2]?.position;if(cam&&(cam.x>.2||cam.z<-1||cam.z>3.8))return;if(A.objects.mirrorFog?.level>.92)return;o++%3===0&&B.apply(i,Q)}}',
        'opt_mirror_cull'
    )

    # (f) Static merged meshes: freeze matrixAutoUpdate = false
    js = replace_once(
        js,
        'n.userData.merged=!0,o.add(n),i++}}',
        'n.userData.merged=!0,n.matrixAutoUpdate=!1,n.updateMatrix(),o.add(n),i++}}',
        'opt_static_merged_matrix'
    )

    # (g) Game.activate -> invalidate shadow cache
    js = replace_once(
        js,
        'return this.gi?.update(I),this.gi?.bind(I),this.physics=this.physicsByZone[A]||=new lL(I),this.physics.sync(),this.player.setZone(I,this.physics),I}',
        'return this.engine._shadowDirty=!0,this.engine._pauseDirty=!0,this.gi?.update(I),this.gi?.bind(I),this.physics=this.physicsByZone[A]||=new lL(I),this.physics.sync(),this.player.setZone(I,this.physics),I}',
        'activate_dirty_shadows'
    )

    # (h) Game.applySettings -> avoid recompiling all shaders on unrelated settings + apply renderScale, showFps, lang + add setLanguage()
    js = replace_once(
        js,
        '''applySettings(){const A=this.data.settings,I=this.engine;I.userSSAO=A.ssao,I.setQuality(A.quality),I.renderer.shadowMap.enabled=A.shadows,I.scene.traverse(C=>{C.material&&(Array.isArray(C.material)?C.material:[C.material]).forEach(i=>{i.needsUpdate=!0})}),I.post.options.outlines=A.outlines,I.post.options.bloom=A.postfx,I.post.options.ssao=A.ssao&&A.quality!=="low",this.fx.enabled=A.postfx,this.haruko.model?.root.traverse(C=>{C.userData.isOutline&&C.name.endsWith("_outline")&&(C.userData.enabledBySetting=A.outlines)}),this.haruko.model?.root.traverse(C=>{C.name?.endsWith("_outline")&&(C.material.visible=A.outlines)}),Object.assign(this.player.settings,{sensitivity:A.sensitivity,fov:A.fov,headBob:A.headBob,invertY:A.invertY}),this.audio.setVolumes({master:A.master,voice:A.voice,sfx:A.sfx,ambience:A.ambience*1.35,music:A.music}),this.ui.subtitlesEnabled=A.subtitles,document.documentElement.style.setProperty("--sub-size",A.subSize+"px")}''',
        '''applySettings(){const A=this.data.settings,I=this.engine,shChanged=this._prevShadows!==A.shadows;this._prevShadows=A.shadows,window.__hkSetLang(A.lang||"ru"),I.userSSAO=A.ssao,I.setQuality(A.quality,A.renderScale||1),I.setShowFps(!!A.showFps),I.renderer.shadowMap.enabled=A.shadows,shChanged&&(I._shadowDirty=!0,I.scene.traverse(C=>{C.material&&(Array.isArray(C.material)?C.material:[C.material]).forEach(i=>{i.needsUpdate=!0})})),I.post.options.outlines=A.outlines,I.post.options.bloom=A.postfx,I.post.options.ssao=A.ssao&&!!(YE[A.quality]?.ssao),I._pauseDirty=!0,this.fx.enabled=A.postfx,this.haruko.model?.root.traverse(C=>{C.userData.isOutline&&C.name.endsWith("_outline")&&(C.userData.enabledBySetting=A.outlines)}),this.haruko.model?.root.traverse(C=>{C.name?.endsWith("_outline")&&(C.material.visible=A.outlines)}),Object.assign(this.player.settings,{sensitivity:A.sensitivity,fov:A.fov,headBob:A.headBob,invertY:A.invertY}),this.audio.setVolumes({master:A.master,voice:A.voice,sfx:A.sfx,ambience:A.ambience*1.35,music:A.music}),this.ui.subtitlesEnabled=A.subtitles,document.documentElement.style.setProperty("--sub-size",A.subSize+"px")}setLanguage(A,{keepSettingsTab:I=null}={}){const lang=A==="en"?"en":"ru";this.data.settings.lang=lang,window.__hkSetLang(lang),this.persist(),this.ui.applyLang(),window.__hkRefreshTextures(),this.engine._pauseDirty=!0,this.menuMode&&this.menus.mainEl&&this.menus.showMain(),this.inPlay&&this.engine.paused&&this.menus.pauseEl&&this.menus.showPause()}''',
        'opt_applySettings_and_setLanguage'
    )

    # =========================================================================
    # 3.13 DUAL RU/EN VOICE ACTING PATCH (224 EN MP3s + lazy unpacker + switcher + EN lip-sync)
    # =========================================================================
    v_info = validate_voice_en_dir()
    print(f"Applying RU/EN voice patch: {v_info['count']} EN lines ({v_info['total_mb']} MB, model={v_info['model']})...")
    voice_patched = apply_voice_en_patch({
        'i18n_boot_js': i18n_boot_js,
        'assets_blob': assets_blob,
        'js': js,
    })
    i18n_boot_js = voice_patched['i18n_boot_js']
    assets_blob = voice_patched['assets_blob']
    js = voice_patched['js']

    # =========================================================================
    # 3.14 HARUKO FIXED WHITE HOME T-SHIRT PATCH (mode="home_fixed")
    # =========================================================================
    print('Applying Haruko fixed white t-shirt patch (mode="home_fixed")...')
    js = apply_outfit_option(js, mode='home_fixed')

    # =========================================================================
    # 3.15 HARUKO HAIR PHYSICS & SMOOTH LIGHTING FIX
    # =========================================================================
    print('Applying Haruko hair physics & lighting patch...')
    js = apply_hair_fix(js)

    # =========================================================================
    # 4. REASSEMBLE HTML & VERIFY SYNTAX WITH NODE.JS
    # =========================================================================
    out_html = (
        head_and_style
        + between_style_and_body
        + i18n_boot_js
        + assets_blob
        + '<script type="module">'
        + js
        + tail_html
    )

    with open(OUT_HTML, 'w', encoding='utf-8') as f:
        f.write(out_html)
    print(f'Wrote patched HTML: {OUT_HTML} ({len(out_html)} chars, {os.path.getsize(OUT_HTML) / (1024 * 1024):.2f} MB)')

    # Syntax-check BOTH scripts with node --check!
    boot_js_path = os.path.join(SCRATCH, 'check_boot.js')
    mod_js_path = os.path.join(SCRATCH, 'check_module.mjs')

    boot_script_inner = i18n_boot_js.split('<script>\n', 1)[1].rsplit('</script>', 1)[0]
    with open(boot_js_path, 'w', encoding='utf-8') as f:
        f.write(boot_script_inner)
    with open(mod_js_path, 'w', encoding='utf-8') as f:
        f.write(js)

    for label, path in [('bootstrap <script>', boot_js_path), ('module <script type="module">', mod_js_path)]:
        res = subprocess.run(['node', '--check', path], capture_output=True, text=True)
        if res.returncode != 0:
            print(f'SYNTAX ERROR in {label}:')
            print(res.stderr)
            sys.exit(1)
        print(f'node --check PASSED for {label}!')

    # Verify all embedded assets, outfit & hair patches, and zero leaked API keys in final HTML
    all_tags = re.findall(r'<script type="text/plain" data-p="([^"]+)"', out_html)
    ru_tags = re.findall(r'<script type="text/plain" data-p="assets/voice/([^"]+)"', out_html)
    en_tags = re.findall(r'<script type="text/plain" data-p="assets/voice_en/([^"]+)"', out_html)
    assert len(all_tags) == 481, f'Expected 481 total embedded assets, got {len(all_tags)}'
    assert len(ru_tags) == 225 and len(en_tags) == 225, f'Expected 225 RU & 225 EN voice tags, got RU={len(ru_tags)}, EN={len(en_tags)}'
    assert set(ru_tags) == set(en_tags), f'RU/EN voice filename mismatch: {set(ru_tags) ^ set(en_tags)}'
    assert 'function Hq_fixShirt(' in js and 'Hq_fixShirt(C.scene)' in js, 'Missing home_fixed shirt patch!'
    assert 'omega:28,inertia:.08,pin:3,max:.04' in js, 'Missing hair physics patch!'
    assert 'sk-fish-' not in out_html and 'Bearer ' not in out_html, 'API key string detected in output HTML!'
    print(f'Assets verified: {len(all_tags)} total ({len(ru_tags)} RU voice + {len(en_tags)} EN voice + {len(all_tags)-len(ru_tags)-len(en_tags)} base), 0 leaked secrets!')
    print('Verified patches present: home_fixed white shirt + framerate-independent hair solver + crisp Max graphics + RU/EN i18n & 224 EN voices!')

    print('ALL PATCHES APPLIED AND SYNTAX-VERIFIED SUCCESSFULLY!')


if __name__ == '__main__':
    main()

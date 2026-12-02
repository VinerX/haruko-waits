# -*- coding: utf-8 -*-
"""
Self-contained RU/EN dual voice-acting patch for "Haruko Waits" (Харуко ждёт).

Adds:
1. Embedding of `assets/voice_en/manifest.json` and all 224 `assets/voice_en/<id>.mp3`
   files alongside the untouched Russian `assets/voice/...` assets.
2. Lazy on-demand base64 decoding for voice `.mp3` assets in the bootstrap unpacker
   so embedding 224 extra English MP3s adds ZERO startup unpacking bloat (manifests
   and all non-MP3 assets remain eagerly unpacked with the 18ms-yield progress loop).
3. `window.__hkTrEn` unconditional RU->EN lookup so English lip-sync uses English text
   even when the UI language is Russian and `voiceLang` is manually set to `"en"`.
4. `voiceLang` setting (`"auto"` | `"ru"` | `"en"`) in `Qw` defaults, `v4()` validation,
   Settings -> Language, and Settings -> Audio, with live RU/EN voice status cards.
5. Dual-language Audio engine (`jm`) loading both `assets/voice/manifest.json` (RU)
   and `assets/voice_en/manifest.json` (EN), per-`${lang}:${id}` AudioBuffer caching,
   instant mid-game `setVoiceLang(lang)`, and natural English + Russian viseme mapping
   in `Pm(g)` (keeping Russian lip-sync 100% bit-for-bit intact).

Public API:
- `apply_voice_en_patch(html_or_parts, voice_en_dir=..., embed_assets=True)`
- `build_voice_en_asset_tags(voice_en_dir=..., expected_count=224)`
- `validate_voice_en_dir(voice_en_dir=..., expected_count=224)`
- `patch_boot_script(boot_str)`
- `patch_module_js(js_str)`
- `verify_js_syntax(boot_js, module_js)`
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict, Union

SCRATCH_DIR = os.environ.get('HARUKO_WORK_DIR', os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets')))
DEFAULT_VOICE_EN_DIR = os.path.join(SCRATCH_DIR, 'voice_en')

# Additional RU -> EN UI strings for the voice language selector
VOICE_EN_UI_STRINGS: Dict[str, str] = {
    'Авто': 'Auto',
    'Русский': 'Russian',
    'Язык озвучки': 'Voice language',
    'авто — по языку игры': 'auto — follows game language',
}

_VOICE_EN_TAG_RE = re.compile(
    r'<script type="text/plain" data-p="assets/voice_en/[^"]*"[^>]*>[^<]*</script>\n?'
)


def replace_once(text: str, old: str, new: str, label: str) -> str:
    """Replace an exact single occurrence or fail loudly."""
    cnt = text.count(old)
    if cnt != 1:
        raise RuntimeError(
            f'voice_en_patch [{label}] expected 1 match, found {cnt}!\n'
            f'Target start: {old[:140]!r}'
        )
    return text.replace(old, new, 1)


def _is_valid_mp3_bytes(data: bytes) -> bool:
    """Quick structural header check (ID3 tag or MPEG frame sync)."""
    if len(data) < 1000:
        return False
    if data[:3] == b'ID3':
        return True
    # MPEG audio frame sync: 11 set bits (0xFF followed by 0xE0..0xFF)
    if data[0] == 0xFF and (data[1] & 0xE0) == 0xE0:
        return True
    return False


def validate_voice_en_dir(
    voice_en_dir: str = DEFAULT_VOICE_EN_DIR,
    expected_count: int = 224,
) -> Dict[str, Any]:
    """Validate `manifest.json` and all referenced `<id>.mp3` files in `voice_en_dir`."""
    manifest_path = os.path.join(voice_en_dir, 'manifest.json')
    if not os.path.isfile(manifest_path):
        raise FileNotFoundError(f'Missing English voice manifest: {manifest_path}')

    with open(manifest_path, 'rb') as f:
        manifest_bytes = f.read()

    manifest_text = manifest_bytes.decode('utf-8')
    if 'sk-fish-' in manifest_text or 'Bearer ' in manifest_text:
        raise ValueError('Security error: API key material detected inside manifest.json!')

    manifest = json.loads(manifest_text)
    lines = manifest.get('lines')
    if not isinstance(lines, dict) or not lines:
        raise ValueError(f'Invalid manifest.json: missing non-empty "lines" dict in {manifest_path}')

    if expected_count and len(lines) != expected_count:
        raise ValueError(
            f'Expected {expected_count} lines in {manifest_path}, found {len(lines)}'
        )

    total_bytes = len(manifest_bytes)
    missing = []
    invalid = []
    line_ids = sorted(lines.keys())

    for line_id in line_ids:
        mp3_path = os.path.join(voice_en_dir, f'{line_id}.mp3')
        if not os.path.isfile(mp3_path):
            missing.append(line_id)
            continue
        with open(mp3_path, 'rb') as f:
            data = f.read()
        if not _is_valid_mp3_bytes(data):
            invalid.append((line_id, len(data), data[:4]))
            continue
        total_bytes += len(data)

    if missing:
        raise FileNotFoundError(
            f'Missing {len(missing)} English voice MP3s in {voice_en_dir}: {missing[:10]}'
        )
    if invalid:
        raise ValueError(
            f'Invalid/truncated English voice MP3s ({len(invalid)}): {invalid[:10]}'
        )

    return {
        'dir': voice_en_dir,
        'count': len(line_ids),
        'total_bytes': total_bytes,
        'total_mb': round(total_bytes / (1024 * 1024), 2),
        'voice': manifest.get('voice'),
        'model': manifest.get('model'),
        'line_ids': line_ids,
    }


def build_voice_en_asset_tags(
    voice_en_dir: str = DEFAULT_VOICE_EN_DIR,
    expected_count: int = 224,
) -> str:
    """
    Encode `assets/voice_en/manifest.json` and all `<id>.mp3` files into
    `<script type="text/plain" data-p="assets/voice_en/..." data-t="...">` tags.
    """
    info = validate_voice_en_dir(voice_en_dir, expected_count=expected_count)
    tags = []

    manifest_path = os.path.join(voice_en_dir, 'manifest.json')
    with open(manifest_path, 'rb') as f:
        m_b64 = base64.b64encode(f.read()).decode('ascii')
    tags.append(
        f'<script type="text/plain" data-p="assets/voice_en/manifest.json" '
        f'data-t="application/json">{m_b64}</script>\n'
    )

    for line_id in info['line_ids']:
        mp3_path = os.path.join(voice_en_dir, f'{line_id}.mp3')
        with open(mp3_path, 'rb') as f:
            b64 = base64.b64encode(f.read()).decode('ascii')
        tags.append(
            f'<script type="text/plain" data-p="assets/voice_en/{line_id}.mp3" '
            f'data-t="audio/mpeg">{b64}</script>\n'
        )

    return ''.join(tags)


def patch_boot_script(boot_str: str) -> str:
    """
    Patch the bootstrap `<script>` block (from `build_patched.py`):
    - Adds RU->EN strings for the voice language selector into `EN`.
    - Exposes `window.__hkTrEn` for unconditional RU->EN text lookup (English lip-sync).
    - Upgrades the asset unpacker to lazily base64-decode `assets/voice/*.mp3` and
      `assets/voice_en/*.mp3` on first `fetch()` while eagerly unpacking manifests and
      all visual/3D/WASM assets with the 18ms-yield progress loop.
    """
    out = boot_str

    # 1. Inject voice UI strings into EN dictionary
    extra_en_json = json.dumps(VOICE_EN_UI_STRINGS, ensure_ascii=False, separators=(',', ':'))
    out = replace_once(
        out,
        '  const CYR_RE = /[А-Яа-яЁё]/;',
        f'  Object.assign(EN, {extra_en_json});\n  const CYR_RE = /[А-Яа-яЁё]/;',
        'boot_inject_voice_en_strings',
    )

    # 2. Expose unconditional RU->EN translator for English lip-sync regardless of UI lang
    out = replace_once(
        out,
        '  window.__hkTr = tr;',
        (
            '  window.__hkTr = tr;\n'
            '  window.__hkTrEn = (s) => (typeof s === \'string\' && '
            'Object.prototype.hasOwnProperty.call(EN, s) ? EN[s] : s);'
        ),
        'boot_expose_hkTrEn',
    )

    # 3. Lazy voice MP3 decoding in unpacker (zero startup bloat for 448 embedded MP3s)
    old_unpacker = (
        '  const nativeFetch = window.fetch.bind(window);\n'
        '  const urls = new Map();\n'
        '  const key = (u) => { const s = String(u && u.url ? u.url : u).split(\'#\')[0].split(\'?\')[0]; const i = s.indexOf(\'assets/\'); return i < 0 ? null : s.slice(i); };\n'
        '  window.fetch = (input, init) => { const hit = urls.get(key(input)); return hit ? nativeFetch(hit, init) : nativeFetch(input, init); };\n'
        '  const src = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, \'src\');\n'
        '  Object.defineProperty(HTMLImageElement.prototype, \'src\', { get: src.get, set(v) { src.set.call(this, urls.get(key(v)) || v); } });\n'
        '  const decode = (text) => {\n'
        '    const bytes = new Uint8Array(Math.floor(text.length / 4) * 3 - (text.endsWith(\'==\') ? 2 : text.endsWith(\'=\') ? 1 : 0));\n'
        '    let at = 0;\n'
        '    for (let i = 0; i < text.length; i += 1048576) {\n'
        '      const bin = atob(text.slice(i, i + 1048576));\n'
        '      for (let k = 0; k < bin.length; k++) bytes[at++] = bin.charCodeAt(k);\n'
        '    }\n'
        '    return bytes;\n'
        '  };\n'
        '  window.__packReady = new Promise((resolve) => {\n'
        '    addEventListener(\'DOMContentLoaded\', async () => {\n'
        '      const label = document.querySelector(\'.loading p\'), bar = document.querySelector(\'.loading .barline i\');\n'
        '      const items = [...document.querySelectorAll(\'script[data-p]\')];\n'
        '      let t0 = performance.now();\n'
        '      for (let i = 0; i < items.length; i++) {\n'
        '        const el = items[i];\n'
        '        const blob = new Blob([decode(el.textContent)], { type: el.dataset.t });\n'
        '        urls.set(el.dataset.p, URL.createObjectURL(blob));\n'
        '        el.remove();\n'
        '        const now = performance.now();\n'
        '        if (now - t0 > 18 || i === items.length - 1) {\n'
        '          if (label) label.textContent = tr(\'Распаковываем игру… \' + Math.round(((i + 1) / items.length) * 100) + \'%\');\n'
        '          if (bar) bar.style.width = Math.round(((i + 1) / items.length) * 30) + \'%\';\n'
        '          await new Promise((r) => setTimeout(r, 0));\n'
        '          t0 = performance.now();\n'
        '        }\n'
        '      }\n'
        '      resolve();\n'
        '    });\n'
        '  });'
    )

    new_unpacker = (
        '  const nativeFetch = window.fetch.bind(window);\n'
        '  const urls = new Map();\n'
        '  const lazy = new Map();\n'
        '  const key = (u) => { const s = String(u && u.url ? u.url : u).split(\'#\')[0].split(\'?\')[0]; const i = s.indexOf(\'assets/\'); return i < 0 ? null : s.slice(i); };\n'
        '  const decode = (text) => {\n'
        '    text = text.trim();\n'
        '    const bytes = new Uint8Array(Math.floor(text.length / 4) * 3 - (text.endsWith(\'==\') ? 2 : text.endsWith(\'=\') ? 1 : 0));\n'
        '    let at = 0;\n'
        '    for (let i = 0; i < text.length; i += 1048576) {\n'
        '      const bin = atob(text.slice(i, i + 1048576));\n'
        '      for (let k = 0; k < bin.length; k++) bytes[at++] = bin.charCodeAt(k);\n'
        '    }\n'
        '    return bytes;\n'
        '  };\n'
        '  window.fetch = (input, init) => {\n'
        '    const k = key(input);\n'
        '    let hit = urls.get(k);\n'
        '    if (!hit && k && lazy.has(k)) {\n'
        '      const item = lazy.get(k);\n'
        '      lazy.delete(k);\n'
        '      hit = URL.createObjectURL(new Blob([decode(item.b64)], { type: item.type }));\n'
        '      urls.set(k, hit);\n'
        '    }\n'
        '    return hit ? nativeFetch(hit, init) : nativeFetch(input, init);\n'
        '  };\n'
        '  const src = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, \'src\');\n'
        '  Object.defineProperty(HTMLImageElement.prototype, \'src\', { get: src.get, set(v) { src.set.call(this, urls.get(key(v)) || v); } });\n'
        '  window.__packReady = new Promise((resolve) => {\n'
        '    addEventListener(\'DOMContentLoaded\', async () => {\n'
        '      const label = document.querySelector(\'.loading p\'), bar = document.querySelector(\'.loading .barline i\');\n'
        '      const items = [...document.querySelectorAll(\'script[data-p]\')];\n'
        '      let t0 = performance.now();\n'
        '      for (let i = 0; i < items.length; i++) {\n'
        '        const el = items[i];\n'
        '        const p = el.dataset.p;\n'
        '        if (p && p.endsWith(\'.mp3\') && (p.startsWith(\'assets/voice/\') || p.startsWith(\'assets/voice_en/\'))) {\n'
        '          lazy.set(p, { b64: el.textContent, type: el.dataset.t || \'audio/mpeg\' });\n'
        '        } else {\n'
        '          const blob = new Blob([decode(el.textContent)], { type: el.dataset.t });\n'
        '          urls.set(p, URL.createObjectURL(blob));\n'
        '        }\n'
        '        el.remove();\n'
        '        const now = performance.now();\n'
        '        if (now - t0 > 18 || i === items.length - 1) {\n'
        '          if (label) label.textContent = tr(\'Распаковываем игру… \' + Math.round(((i + 1) / items.length) * 100) + \'%\');\n'
        '          if (bar) bar.style.width = Math.round(((i + 1) / items.length) * 30) + \'%\';\n'
        '          await new Promise((r) => setTimeout(r, 0));\n'
        '          t0 = performance.now();\n'
        '        }\n'
        '      }\n'
        '      resolve();\n'
        '    });\n'
        '  });'
    )

    out = replace_once(out, old_unpacker, new_unpacker, 'boot_lazy_voice_unpacker')
    return out


def patch_module_js(js_str: str) -> str:
    """
    Patch `module.js` (post-`build_patched.py`) to add full RU/EN voice selection,
    dual manifest loading, `${lang}:${id}` AudioBuffer caching, English + Russian
    viseme mapping in `Pm(g)`, and updated Settings UI (Language & Audio tabs).
    """
    js = js_str

    # 1. Lip-sync viseme mapper Np + Pm(g):
    #    - Keeps every Cyrillic character 100% identical to original Russian lip-sync.
    #    - Adds English vowels (a->A, o->O, u->U, e->E, i/y->I), bilabials (m/b/p->closed),
    #      labiodentals (f/v->I light), rounded w->U, common digraphs (oo->U, ee->I),
    #      and silent word-final 'e' suppression for natural English mouth movement.
    old_lipsync = (
        'const Np={а:"A",я:"A",о:"O",ё:"O",у:"U",ю:"U",э:"E",е:"E",и:"I",ы:"I"};'
        'function Pm(g){const A=[];for(const I of g.toLowerCase())'
        'Np[I]?A.push({v:Np[I],w:1}):'
        '"мбп".includes(I)?A.push({v:null,w:.45}):'
        '"фв".includes(I)?A.push({v:"I",w:.4,k:.35}):'
        '/[a-z]/.test(I)?A.push({v:"E",w:.5,k:.6}):'
        '/[а-ъь]/.test(I)?A.push({v:"E",w:.38,k:.32}):'
        '/[0-9]/.test(I)?A.push({v:"A",w:1.2}):'
        'I===" "?A.push({v:null,w:.12}):'
        '",;:—".includes(I)?A.push({v:null,w:1.1,pause:!0}):'
        '".!?…".includes(I)&&A.push({v:null,w:2.2,pause:!0});return A}'
    )
    new_lipsync = (
        'const Np={а:"A",я:"A",о:"O",ё:"O",у:"U",ю:"U",э:"E",е:"E",и:"I",ы:"I",'
        'a:"A",o:"O",u:"U",e:"E",i:"I",y:"I"};'
        'function Pm(g){const A=[],s=g.toLowerCase();'
        'for(let j=0;j<s.length;j++){const I=s[j],nx=s[j+1]||"";'
        'if(I==="o"&&nx==="o"){A.push({v:"U",w:1.25});j++;continue}'
        'if(I==="e"&&nx==="e"){A.push({v:"I",w:1.2});j++;continue}'
        'if(I==="e"&&!/[a-z]/.test(nx)&&j>=2&&/[b-df-hj-np-tv-xz]/.test(s[j-1])'
        '&&!(s[j-1]==="l"&&j>=3&&/[b-df-hj-np-tv-xz]/.test(s[j-2]))){'
        'let k=j-1,hv=!1;for(;k>=0&&/[a-z]/.test(s[k]);k--)if("aeiouy".includes(s[k])){hv=!0;break}'
        'if(hv)continue}'
        'Np[I]?A.push({v:Np[I],w:1}):'
        '"мбпmbp".includes(I)?A.push({v:null,w:.45}):'
        '"фвfv".includes(I)?A.push({v:"I",w:.4,k:.35}):'
        'I==="w"?A.push({v:"U",w:.42,k:.45}):'
        '/[а-ъьa-z]/.test(I)?A.push({v:"E",w:.38,k:.32}):'
        '/[0-9]/.test(I)?A.push({v:"A",w:1.2}):'
        'I===" "?A.push({v:null,w:.12}):'
        '",;:—–".includes(I)?A.push({v:null,w:1.1,pause:!0}):'
        '".!?…".includes(I)&&A.push({v:null,w:2.2,pause:!0})}return A}'
    )
    js = replace_once(js, old_lipsync, new_lipsync, 'lipsync_Np_Pm')

    # 2. Audio class `jm`: constructor fields + dual manifest init + setVoiceLang + voice card helper
    old_jm_init = (
        'this.buffers=new Map,this.manifest=null,this.current=null,'
        'this.voiceStatus="проверяется",this.setRoom("living"),this.setVolumes(this.volumes)}'
        'async init(){try{const A=await fetch(gc+"voice/manifest.json");'
        'if(!A.ok)throw new Error(A.status);this.manifest=await A.json();'
        'const I=Object.keys(this.manifest.lines).length,'
        'C=Object.values(Qa).filter(([i])=>/[а-яё]/i.test(ta(i))).length;'
        'this.voiceStatus=I>=C?`озвучка загружена (${I} реплик)`:'
        '`озвучено ${I} из ${C}, остальное субтитрами`}'
        'catch{this.voiceStatus="озвучка не найдена — только субтитры"}}'
    )
    new_jm_init = (
        'this.buffers=new Map,this.manifest=null,this.manifests={ru:null,en:null},'
        'this.voiceLang="ru",this.voiceCounts={ru:0,en:0,total:0},this.current=null,'
        'this.voiceStatus="проверяется",this.setRoom("living"),this.setVolumes(this.volumes)}'
        'async init(){'
        'const A=async I=>{try{const C=await fetch(gc+I+"/manifest.json");'
        'if(!C.ok)return null;const i=await C.json();return i&&i.lines?i:null}catch{return null}};'
        'const[I,C]=await Promise.all([A("voice"),A("voice_en")]);'
        'this.manifests={ru:I,en:C};'
        'const i=Object.values(Qa).filter(([B])=>/[а-яё]/i.test(ta(B))).length;'
        'this.voiceCounts={ru:I?Object.keys(I.lines).length:0,en:C?Object.keys(C.lines).length:0,total:i},'
        'this.manifest=this.manifests[this.voiceLang]||this.manifests.ru||this.manifests.en||null,'
        'this._updateVoiceStatus()}'
        'setVoiceLang(A){'
        'const I=A==="en"?"en":"ru";'
        'this.voiceLang=I,'
        'this.manifest=this.manifests?.[I]||this.manifests?.ru||this.manifests?.en||null,'
        'this._updateVoiceStatus()}'
        'getActiveVoiceLang(){'
        'return this.voiceLang==="en"&&this.manifests?.en?"en":'
        'this.voiceLang==="ru"&&this.manifests?.ru?"ru":'
        'this.manifests?.ru?"ru":this.manifests?.en?"en":"ru"}'
        '_updateVoiceStatus(){'
        'const{ru:A,en:I,total:C}=this.voiceCounts||{ru:0,en:0,total:0},'
        'i=this.getActiveVoiceLang(),B=i==="en"?I:A;'
        'if(!A&&!I){this.voiceStatus="озвучка не найдена — только субтитры";return}'
        'this.voiceStatus=B>=C?`озвучка загружена (${B} реплик)`:`озвучено ${B} из ${C}, остальное субтитрами`}'
        'getVoiceCardInfo(A="ru",I="auto"){'
        'const C=A==="en",{ru:i,en:B,total:o}=this.voiceCounts||{ru:0,en:0,total:0},'
        'Q=this.getActiveVoiceLang(),t=Q==="en"?B:i,e=this.manifests?.[Q],'
        'E=y=>`${y} ${{one:"реплика",few:"реплики"}[new Intl.PluralRules("ru").select(y)]||"реплик"}`,'
        's=y=>`${y} ${y===1?"line":"lines"}`,'
        'a=!i&&!B?"off":o>0&&t>=o?"ok":t>0||i>0||B>0?"part":"off",'
        'n=Q==="en"?e?.model||"s2.1-pro-free":C?\'"Reze"\':"«Reze»",'
        'r=Q==="en"?"English":C?"Russian":"Русский",'
        'l=I==="auto"?C?" · Auto":" · Авто":"",'
        'h=C?`Fish Audio Voice · ${r} (${n})${l}`:`Озвучка Fish Audio · ${r} (${n})${l}`;'
        'let c;'
        'if(!i&&!B)c=C?"Voice acting not found — subtitles only.":"Озвучка не найдена — только субтитры.";'
        'else if(i>0&&B>0)c=C?`RU: ${s(i)} · EN: ${s(B)} loaded offline. Pre-recorded — no internet needed.`:'
        '`Загружено офлайн: RU — ${E(i)}, EN — ${E(B)}. Реплики записаны заранее, интернет не нужен.`;'
        'else if(i>0)c=C?`RU: ${s(i)} loaded offline (EN voice pack not embedded). Pre-recorded — no internet needed.`:'
        '`Загружено офлайн: RU — ${E(i)} (английская озвучка не встроена). Реплики записаны заранее, интернет не нужен.`;'
        'else c=C?`EN: ${s(B)} loaded offline (RU voice pack not found). Pre-recorded — no internet needed.`:'
        '`Загружено офлайн: EN — ${E(B)} (русская озвучка не найдена). Реплики записаны заранее, интернет не нужен.`;'
        'return{state:a,title:h,body:c,activeLang:Q,actLabel:r,modelName:n,ru:i,en:B,total:o}}'
    )
    js = replace_once(js, old_jm_init, new_jm_init, 'jm_init_and_voice_lang')

    # 3. Audio class `jm`: load (per `${lang}:${id}` cache) + preload + speak (EN/RU path & lip-sync text)
    old_jm_speak = (
        'async load(A){if(this.buffers.has(A))return this.buffers.get(A);'
        'const I=(async()=>{if(!this.manifest?.lines[A])return null;'
        'try{const C=await fetch(`${gc}voice/${A}.mp3?h=${this.manifest.lines[A].hash}`);'
        'return C.ok?await this.ctx.decodeAudioData(await C.arrayBuffer()):null}'
        'catch(C){return console.warn("голос не загрузился:",A,C.message),null}})();'
        'return this.buffers.set(A,I),I}'
        'preload(A){A.forEach(I=>this.load(I))}'
        'async speak(A,{position:I=null,occlusion:C=null,fx:i=null}={}){'
        'this.stopVoice();const B=Qa[A];if(!B)throw new Error("нет реплики "+A);'
        'const o=B[0],Q=ta(o),t=this.token=(this.token||0)+1,e=await this.load(A);'
        'if(t!==this.token)return null;'
        'const E=this.ctx,s=Zm(Q,e),a=o.includes("[whispering]");'
        'o.includes("[cold]")&&(i=i||"cold");'
        'const n={id:A,text:Q,track:s,startTime:E.currentTime+.03,stopped:!1,nodes:[],rate:i==="cold"?.94:1};'
    )
    new_jm_speak = (
        'async load(A,I=this.getActiveVoiceLang()){'
        'const C=I==="en"&&this.manifests?.en?.lines?.[A]?"en":'
        'I==="ru"&&this.manifests?.ru?.lines?.[A]?"ru":'
        'this.manifests?.ru?.lines?.[A]?"ru":'
        'this.manifests?.en?.lines?.[A]?"en":null;'
        'if(!C)return null;'
        'const i=`${C}:${A}`;'
        'if(this.buffers.has(i))return this.buffers.get(i);'
        'const B=this.manifests[C].lines[A],o=C==="en"?"voice_en":"voice",'
        'Q=(async()=>{try{'
        'const t=await fetch(`${gc}${o}/${A}.mp3?h=${B.hash}`);'
        'return t.ok?await this.ctx.decodeAudioData(await t.arrayBuffer()):null}'
        'catch(t){return console.warn("голос не загрузился:",i,t.message),null}})();'
        'return this.buffers.set(i,Q),Q}'
        'preload(A){const I=this.getActiveVoiceLang();A.forEach(C=>this.load(C,I))}'
        'async speak(A,{position:I=null,occlusion:C=null,fx:i=null}={}){'
        'this.stopVoice();const B=Qa[A];if(!B)throw new Error("нет реплики "+A);'
        'const o=B[0],Q=ta(o),'
        'vReq=this.getActiveVoiceLang(),'
        'vLang=vReq==="en"&&this.manifests?.en?.lines?.[A]?"en":'
        'vReq==="ru"&&this.manifests?.ru?.lines?.[A]?"ru":'
        'this.manifests?.ru?.lines?.[A]?"ru":'
        'this.manifests?.en?.lines?.[A]?"en":vReq,'
        't=this.token=(this.token||0)+1,e=await this.load(A,vLang);'
        'if(t!==this.token)return null;'
        'const E=this.ctx,'
        'lipText=vLang==="en"?(window.__hkTrEn?window.__hkTrEn(Q):window.__hkTr?window.__hkTr(Q):Q):Q,'
        's=Zm(lipText,e),a=o.includes("[whispering]");'
        'o.includes("[cold]")&&(i=i||"cold");'
        'const n={id:A,lang:vLang,text:lipText,track:s,startTime:E.currentTime+.03,stopped:!1,nodes:[],rate:i==="cold"?.94:1};'
    )
    js = replace_once(js, old_jm_speak, new_jm_speak, 'jm_load_preload_speak')

    # 4. Settings defaults `Qw` + `v4()` validation: add `voiceLang: "auto"`
    old_qw_v4 = (
        'const lM="haruko-waits-v1",Qw={quality:"max",renderScale:1,shadows:!0,outlines:!0,'
        'postfx:!0,ssao:!0,showFps:!1,lang:"ru",sensitivity:1,fov:72,headBob:!0,invertY:!1,'
        'master:.9,voice:1,sfx:.85,ambience:.8,music:.6,subtitles:!0,subSize:22};'
        'function v4(){try{const g=JSON.parse(localStorage.getItem(lM)||"{}");'
        'const st={...Qw,...g.settings||{}};if(!st._qMax){st.quality="max",st.renderScale=1,st._qMax=1}'
        'if(!YE[st.quality])st.quality="max";'
    )
    new_qw_v4 = (
        'const lM="haruko-waits-v1",Qw={quality:"max",renderScale:1,shadows:!0,outlines:!0,'
        'postfx:!0,ssao:!0,showFps:!1,lang:"ru",voiceLang:"auto",sensitivity:1,fov:72,headBob:!0,invertY:!1,'
        'master:.9,voice:1,sfx:.85,ambience:.8,music:.6,subtitles:!0,subSize:22};'
        'function v4(){try{const g=JSON.parse(localStorage.getItem(lM)||"{}");'
        'const st={...Qw,...g.settings||{}};if(!st._qMax){st.quality="max",st.renderScale=1,st._qMax=1}'
        'if(!YE[st.quality])st.quality="max";'
        'if(!["auto","ru","en"].includes(st.voiceLang))st.voiceLang="auto";'
    )
    js = replace_once(js, old_qw_v4, new_qw_v4, 'settings_Qw_v4_voiceLang')

    # 5. Settings UI `Wq`: Audio tab & Language tab with `voiceLang` selector & live RU/EN cards
    old_wq_tabs = (
        'sound:["Звук","speaker",()=>{n("Общая громкость","master",0,1,.02,h),'
        'n("Голос Харуко","voice",0,1.4,.02,h),n("Эффекты","sfx",0,1.2,.02,h),'
        'n("Атмосфера","ambience",0,1.2,.02,h),n("Музыка","music",0,1.2,.02,h);'
        'const rawS=I.audio.voiceStatus,'
        'G=rawS.startsWith("озвучка загружена")?"ok":rawS.startsWith("озвучено")?"part":"off",'
        'k=window.__hkLang==="en"?T(rawS):rawS.replace(/(\\d+) реплик(?=\\))/,'
        '(N,U)=>`${U} ${{one:"реплика",few:"реплики"}[new Intl.PluralRules("ru").select(Number(U))]||"реплик"}`),'
        'f=bA("div","voice-card "+G,E);bA("div","voice-icon",f).innerHTML=he("wave");'
        'const M=bA("div","",f);bA("b","",M,T("Голос Fish Audio · «Reze»")),'
        'bA("span","",M,k[0].toUpperCase()+k.slice(1)+T(". Реплики записаны заранее, интернет для игры не нужен.")),'
        'bA("i","voice-dot",f)}],'
        'subtitles:["Субтитры","subs",()=>{const k=()=>{G.style.fontSize=C.subSize+"px",'
        'G.classList.toggle("off",!C.subtitles),'
        'f.textContent=T(C.subtitles?"Ой, ты наконец пришёл…":"субтитры выключены")};'
        'r("Субтитры","subtitles","",()=>k()),'
        'l("Размер текста","subSize",[[18,"Мелкий"],[22,"Обычный"],[28,"Крупный"]],"",()=>k());'
        'const G=bA("div","sub-demo",E);bA("em","",G,T("Харуко"));const f=bA("span","",G);k()}],'
        'language:["Язык","globe",()=>{l("Язык игры","lang",[["ru","Русский"],["en","English"]],'
        '"интерфейс, субтитры и надписи",()=>{I.setLanguage(C.lang,{keepSettingsTab:"language"}),'
        'closePanel(!0),this.showSettings("language")});const f=bA("div","voice-card ok",E);'
        'bA("div","voice-icon",f).innerHTML=he("globe");const M=bA("div","",f);'
        'bA("b","",M,T("Локализация текста")),'
        'bA("span","",M,T("Интерфейс, субтитры, записки и надписи переведены на английский. Озвучка Харуко остаётся на языке оригинала (RU).")),'
        'bA("i","voice-dot",f)}]};'
    )
    new_wq_tabs = (
        'sound:["Звук","speaker",()=>{n("Общая громкость","master",0,1,.02,h),'
        'n("Голос Харуко","voice",0,1.4,.02,h),n("Эффекты","sfx",0,1.2,.02,h),'
        'n("Атмосфера","ambience",0,1.2,.02,h),n("Музыка","music",0,1.2,.02,h);'
        'let f=null,vb=null,vs=null;'
        'const uC=()=>{const inf=I.audio.getVoiceCardInfo(window.__hkLang,C.voiceLang||"auto");'
        'f.className="voice-card "+inf.state,vb.textContent=inf.title,vs.textContent=inf.body};'
        'l("Язык озвучки","voiceLang",[["auto","Авто"],["ru","Русский"],["en","English"]],'
        '"авто — по языку игры",()=>{I.menuMode&&(I.audio.stopVoice(),I.ui.hideSubtitle()),uC(),I.persist()});'
        'f=bA("div","voice-card",E),bA("div","voice-icon",f).innerHTML=he("wave");'
        'const M=bA("div","",f);vb=bA("b","",M,""),vs=bA("span","",M,""),bA("i","voice-dot",f),uC()}],'
        'subtitles:["Субтитры","subs",()=>{const k=()=>{G.style.fontSize=C.subSize+"px",'
        'G.classList.toggle("off",!C.subtitles),'
        'f.textContent=T(C.subtitles?"Ой, ты наконец пришёл…":"субтитры выключены")};'
        'r("Субтитры","subtitles","",()=>k()),'
        'l("Размер текста","subSize",[[18,"Мелкий"],[22,"Обычный"],[28,"Крупный"]],"",()=>k());'
        'const G=bA("div","sub-demo",E);bA("em","",G,T("Харуко"));const f=bA("span","",G);k()}],'
        'language:["Язык","globe",()=>{let f=null,vb=null,vs=null;'
        'const uC=()=>{const inf=I.audio.getVoiceCardInfo(window.__hkLang,C.voiceLang||"auto"),'
        'enUi=window.__hkLang==="en";'
        'f.className="voice-card "+inf.state,'
        'vb.textContent=enUi?"Localization & Voice Acting (RU / EN)":"Локализация и озвучка (RU / EN)",'
        'vs.textContent=inf.ru>0&&inf.en>0?'
        '(enUi?`UI, subtitles, notes & Haruko\'s voice support both RU and EN. Active voice: ${inf.actLabel} (${inf.modelName}) · RU ${inf.ru} / EN ${inf.en} lines offline, no internet needed.`:'
        '`Интерфейс, субтитры, записки и озвучка Харуко доступны на RU и EN. Активный голос: ${inf.actLabel} (${inf.modelName}) · RU ${inf.ru} / EN ${inf.en} реплик офлайн, интернет не нужен.`):inf.body};'
        'l("Язык игры","lang",[["ru","Русский"],["en","English"]],"интерфейс, субтитры и надписи",'
        '()=>{I.setLanguage(C.lang,{keepSettingsTab:"language"}),closePanel(!0),this.showSettings("language")});'
        'l("Язык озвучки","voiceLang",[["auto","Авто"],["ru","Русский"],["en","English"]],'
        '"авто — по языку игры",()=>{I.menuMode&&(I.audio.stopVoice(),I.ui.hideSubtitle()),uC(),I.persist()});'
        'f=bA("div","voice-card",E),bA("div","voice-icon",f).innerHTML=he("globe");'
        'const M=bA("div","",f);vb=bA("b","",M,""),vs=bA("span","",M,""),bA("i","voice-dot",f),uC()}]};'
    )
    js = replace_once(js, old_wq_tabs, new_wq_tabs, 'Wq_sound_and_language_tabs')

    # Preserve both lang and voiceLang on "Defaults" button click
    js = replace_once(
        js,
        'd.onclick=()=>{const keepLang=C.lang||"ru";Object.assign(C,Qw,{lang:keepLang}),this.sound("ui_confirm"),s(),S(D)}',
        'd.onclick=()=>{const keepLang=C.lang||"ru",keepVoice=C.voiceLang||"auto";Object.assign(C,Qw,{lang:keepLang,voiceLang:keepVoice}),this.sound("ui_confirm"),s(),S(D)}',
        'Wq_defaults_keep_voiceLang',
    )

    # 6. Game.resolveVoiceLang() + applySettings() + setLanguage()
    old_game_settings = (
        'applySettings(){const A=this.data.settings,I=this.engine,shChanged=this._prevShadows!==A.shadows;'
        'this._prevShadows=A.shadows,window.__hkSetLang(A.lang||"ru"),I.userSSAO=A.ssao,'
        'I.setQuality(A.quality,A.renderScale||1),I.setShowFps(!!A.showFps),I.renderer.shadowMap.enabled=A.shadows,'
        'shChanged&&(I._shadowDirty=!0,I.scene.traverse(C=>{C.material&&(Array.isArray(C.material)?C.material:[C.material]).forEach(i=>{i.needsUpdate=!0})})),'
        'I.post.options.outlines=A.outlines,I.post.options.bloom=A.postfx,I.post.options.ssao=A.ssao&&!!(YE[A.quality]?.ssao),'
        'I._pauseDirty=!0,this.fx.enabled=A.postfx,'
        'this.haruko.model?.root.traverse(C=>{C.userData.isOutline&&C.name.endsWith("_outline")&&(C.userData.enabledBySetting=A.outlines)}),'
        'this.haruko.model?.root.traverse(C=>{C.name?.endsWith("_outline")&&(C.material.visible=A.outlines)}),'
        'Object.assign(this.player.settings,{sensitivity:A.sensitivity,fov:A.fov,headBob:A.headBob,invertY:A.invertY}),'
        'this.audio.setVolumes({master:A.master,voice:A.voice,sfx:A.sfx,ambience:A.ambience*1.35,music:A.music}),'
        'this.ui.subtitlesEnabled=A.subtitles,document.documentElement.style.setProperty("--sub-size",A.subSize+"px")}'
        'setLanguage(A,{keepSettingsTab:I=null}={}){const lang=A==="en"?"en":"ru";'
        'this.data.settings.lang=lang,window.__hkSetLang(lang),this.persist(),this.ui.applyLang(),'
        'window.__hkRefreshTextures(),this.engine._pauseDirty=!0,'
        'this.menuMode&&this.menus.mainEl&&this.menus.showMain(),'
        'this.inPlay&&this.engine.paused&&this.menus.pauseEl&&this.menus.showPause()}'
    )
    new_game_settings = (
        'resolveVoiceLang(A=this.data.settings){const v=A?.voiceLang||"auto";'
        'return v==="auto"?(A?.lang==="en"?"en":"ru"):v==="en"?"en":"ru"}'
        'applySettings(){const A=this.data.settings,I=this.engine,shChanged=this._prevShadows!==A.shadows;'
        'this._prevShadows=A.shadows,window.__hkSetLang(A.lang||"ru"),I.userSSAO=A.ssao,'
        'I.setQuality(A.quality,A.renderScale||1),I.setShowFps(!!A.showFps),I.renderer.shadowMap.enabled=A.shadows,'
        'shChanged&&(I._shadowDirty=!0,I.scene.traverse(C=>{C.material&&(Array.isArray(C.material)?C.material:[C.material]).forEach(i=>{i.needsUpdate=!0})})),'
        'I.post.options.outlines=A.outlines,I.post.options.bloom=A.postfx,I.post.options.ssao=A.ssao&&!!(YE[A.quality]?.ssao),'
        'I._pauseDirty=!0,this.fx.enabled=A.postfx,'
        'this.haruko.model?.root.traverse(C=>{C.userData.isOutline&&C.name.endsWith("_outline")&&(C.userData.enabledBySetting=A.outlines)}),'
        'this.haruko.model?.root.traverse(C=>{C.name?.endsWith("_outline")&&(C.material.visible=A.outlines)}),'
        'Object.assign(this.player.settings,{sensitivity:A.sensitivity,fov:A.fov,headBob:A.headBob,invertY:A.invertY}),'
        'this.audio.setVolumes({master:A.master,voice:A.voice,sfx:A.sfx,ambience:A.ambience*1.35,music:A.music}),'
        'this.audio.setVoiceLang(this.resolveVoiceLang(A)),'
        'this.ui.subtitlesEnabled=A.subtitles,document.documentElement.style.setProperty("--sub-size",A.subSize+"px")}'
        'setLanguage(A,{keepSettingsTab:I=null}={}){const lang=A==="en"?"en":"ru";'
        'this.data.settings.lang=lang,window.__hkSetLang(lang),'
        'this.audio.setVoiceLang(this.resolveVoiceLang()),'
        'this.menuMode&&(this.audio.stopVoice(),this.ui.hideSubtitle()),'
        'this.persist(),this.ui.applyLang(),'
        'window.__hkRefreshTextures(),this.engine._pauseDirty=!0,'
        'this.menuMode&&this.menus.mainEl&&this.menus.showMain(),'
        'this.inPlay&&this.engine.paused&&this.menus.pauseEl&&this.menus.showPause()}'
    )
    js = replace_once(js, old_game_settings, new_game_settings, 'Game_applySettings_setLanguage')

    return js


def apply_voice_en_patch(
    html_or_parts: Union[str, Dict[str, str]],
    voice_en_dir: str = DEFAULT_VOICE_EN_DIR,
    embed_assets: bool = True,
    expected_count: int = 224,
) -> Union[str, Dict[str, str]]:
    """
    Apply the complete RU/EN dual voice-acting patch.

    Accepts EITHER:
    - `html_or_parts: str` — full patched HTML (output of `build_patched.py`), returning patched HTML.
    - `html_or_parts: dict` — parts dict with any subset of:
        * `'i18n_boot_js'` or `'boot_js'`
        * `'assets_blob'`
        * `'js'` or `'module_js'`
      returning a new dict with patched values.

    Set `embed_assets=False` for dry-run JS/boot patching when `voice_en/` MP3s are not yet generated.
    """
    asset_tags = (
        build_voice_en_asset_tags(voice_en_dir, expected_count=expected_count)
        if embed_assets
        else ''
    )

    if isinstance(html_or_parts, dict):
        out = dict(html_or_parts)
        for boot_key in ('i18n_boot_js', 'boot_js'):
            if boot_key in out and out[boot_key] is not None:
                out[boot_key] = patch_boot_script(out[boot_key])
        if 'assets_blob' in out and out['assets_blob'] is not None:
            cleaned = _VOICE_EN_TAG_RE.sub('', out['assets_blob'])
            if asset_tags:
                if cleaned and not cleaned.endswith('\n'):
                    cleaned += '\n'
                cleaned += asset_tags
            out['assets_blob'] = cleaned
        for js_key in ('js', 'module_js'):
            if js_key in out and out[js_key] is not None:
                out[js_key] = patch_module_js(out[js_key])
        return out

    if not isinstance(html_or_parts, str):
        raise TypeError(f'Expected str or dict, got {type(html_or_parts).__name__}')

    html = html_or_parts
    first_asset_idx = html.find('<script type="text/plain"')
    module_marker = '<script type="module">'
    module_start_idx = html.find(module_marker)
    module_end_idx = html.rfind('</script>')

    if not (0 < first_asset_idx < module_start_idx < module_end_idx):
        raise ValueError(
            'Could not locate <script type="text/plain"> / <script type="module"> boundaries in HTML'
        )

    head_and_boot = patch_boot_script(html[:first_asset_idx])
    assets_blob = _VOICE_EN_TAG_RE.sub('', html[first_asset_idx:module_start_idx])
    if asset_tags:
        if assets_blob and not assets_blob.endswith('\n'):
            assets_blob += '\n'
        assets_blob += asset_tags
    module_js = patch_module_js(html[module_start_idx + len(module_marker):module_end_idx])
    tail_html = html[module_end_idx:]

    return head_and_boot + assets_blob + module_marker + module_js + tail_html


def verify_js_syntax(boot_js: str, module_js: str) -> None:
    """Run `node --check` on both bootstrap script and ES module in a temporary directory."""
    with tempfile.TemporaryDirectory(prefix='voice_en_check_') as td:
        boot_path = os.path.join(td, 'boot.js')
        mod_path = os.path.join(td, 'module.mjs')
        with open(boot_path, 'w', encoding='utf-8') as f:
            f.write(boot_js)
        with open(mod_path, 'w', encoding='utf-8') as f:
            f.write(module_js)

        for label, path in [('bootstrap <script>', boot_path), ('module <script type="module">', mod_path)]:
            res = subprocess.run(['node', '--check', path], capture_output=True, text=True)
            if res.returncode != 0:
                raise RuntimeError(f'node --check FAILED for {label}:\n{res.stderr}')


def _run_self_test() -> None:
    """
    Dry-run test against scratch/check_boot.js and scratch/check_module.mjs (READ-ONLY)
    plus behavioral Node.js tests for Pm(g) lip-sync, jm dual-voice switching,
    lazy MP3 unpacking, and full HTML embedding with a synthetic mock voice_en dir.
    """
    boot_path = os.path.join(SCRATCH_DIR, 'check_boot.js')
    mod_path = os.path.join(SCRATCH_DIR, 'check_module.mjs')
    with open(boot_path, 'r', encoding='utf-8') as f:
        orig_boot = f.read()
    with open(mod_path, 'r', encoding='utf-8') as f:
        orig_mod = f.read()

    # 1. Dict-mode patch + node --check
    patched = apply_voice_en_patch(
        {'boot_js': orig_boot, 'module_js': orig_mod},
        embed_assets=False,
    )
    verify_js_syntax(patched['boot_js'], patched['module_js'])
    print('[OK] node --check PASSED for patched boot.js and module.mjs!')

    # 2. Synthetic full-HTML round-trip test with mock voice_en assets in a temp dir
    with tempfile.TemporaryDirectory(prefix='voice_en_mock_') as td:
        mock_mp3 = b'ID3\x03\x00\x00\x00\x00\x00\x00' + (b'\xAA' * 1500)
        mock_manifest = {
            'voice': '72552006eb574c62b331c8b1e5e9e5eb',
            'model': 's2.1-pro-free',
            'lines': {
                'pro_01': {'hash': '111111111111', 'bytes': len(mock_mp3)},
                'c1_greet1': {'hash': '222222222222', 'bytes': len(mock_mp3)},
            },
        }
        with open(os.path.join(td, 'manifest.json'), 'w', encoding='utf-8') as f:
            json.dump(mock_manifest, f)
        for lid in mock_manifest['lines']:
            with open(os.path.join(td, f'{lid}.mp3'), 'wb') as f:
                f.write(mock_mp3)

        synth_html = (
            '<!doctype html><html><head></head><body><script>\n'
            + orig_boot
            + '\n</script>\n'
            + '<script type="text/plain" data-p="assets/voice/manifest.json" data-t="application/json">e30=</script>\n'
            + '<script type="text/plain" data-p="assets/voice/pro_01.mp3" data-t="audio/mpeg">SUQz</script>\n'
            + '<script type="module">'
            + orig_mod
            + '</script></body></html>'
        )
        out_html = apply_voice_en_patch(
            synth_html,
            voice_en_dir=td,
            embed_assets=True,
            expected_count=2,
        )
        assert 'data-p="assets/voice/manifest.json"' in out_html
        assert 'data-p="assets/voice/pro_01.mp3"' in out_html
        assert 'data-p="assets/voice_en/manifest.json"' in out_html
        assert 'data-p="assets/voice_en/pro_01.mp3"' in out_html
        assert 'data-p="assets/voice_en/c1_greet1.mp3"' in out_html
        # Extract back & syntax-check both scripts from the reassembled HTML
        m_start = out_html.find('<script type="module">') + len('<script type="module">')
        m_end = out_html.rfind('</script>')
        b_start = out_html.find('<script>\n') + len('<script>\n')
        b_end = out_html.find('\n</script>\n<script type="text/plain"')
        verify_js_syntax(out_html[b_start:b_end], out_html[m_start:m_end])
        print('[OK] Full-HTML round-trip embedding & syntax verification PASSED!')

    # 3. Node.js behavioral tests (Pm Russian parity, Pm English visemes, jm voice switching & caching)
    idx_np_old = orig_mod.find('const Np=')
    idx_pm_end_old = orig_mod.find('function _m(', idx_np_old)
    old_pm_src = orig_mod[idx_np_old:idx_pm_end_old]

    idx_np_new = patched['module_js'].find('const Np=')
    idx_pm_end_new = patched['module_js'].find('function _m(', idx_np_new)
    new_pm_src = patched['module_js'][idx_np_new:idx_pm_end_new]

    idx_jm_new = patched['module_js'].find('class jm{')
    idx_jm_end_new = patched['module_js'].find('const bA=(g,A,I,C)=>', idx_jm_new)
    new_jm_src = patched['module_js'][idx_jm_new:idx_jm_end_new]

    idx_zm_new = patched['module_js'].find('function _m(')
    new_zm_src = patched['module_js'][idx_zm_new:idx_jm_new]

    node_test = f'''
const assert = require('assert');

// --- Test 1: Russian lip-sync bit-for-bit parity ---
const oldPm = (new Function({json.dumps(old_pm_src + '; return Pm;')}) )();
const newPm = (new Function({json.dumps(new_pm_src + '; return Pm;')}) )();

const ruSamples = [
  "Ой, ты наконец пришёл! Я так долго тебя ждала…",
  "Тёма?.. Тёма, ты меня слышишь?",
  "Подожди. Не надо. Пожалуйста, не нажимай…",
  "Только сначала тапочки! Вон те, с ушками.",
  "123 — мама, папа, фото, ветер!"
];
for (const s of ruSamples) {{
  assert.deepStrictEqual(newPm(s), oldPm(s), 'Russian Pm mismatch on: ' + s);
}}

// --- Test 2: English viseme mapping ---
const enHome = newPm("home");
// h(E) o(O) m(null) - silent final e skipped!
assert.deepStrictEqual(enHome.map(x => x.v), ["E", "O", null], 'home visemes: ' + JSON.stringify(enHome));

const enRoom = newPm("room");
// r(E) oo(U) m(null)
assert.deepStrictEqual(enRoom.map(x => x.v), ["E", "U", null], 'room visemes: ' + JSON.stringify(enRoom));

const enWait = newPm("wait");
// w(U) a(A) i(I) t(E)
assert.deepStrictEqual(enWait.map(x => x.v), ["U", "A", "I", "E"], 'wait visemes: ' + JSON.stringify(enWait));

const enFv = newPm("five");
// f(I) i(I) v(I) (silent e skipped)
assert.deepStrictEqual(enFv.map(x => x.v), ["I", "I", "I"], 'five visemes: ' + JSON.stringify(enFv));

const enMbp = newPm("map");
assert.deepStrictEqual(enMbp.map(x => x.v), [null, "A", null], 'map visemes: ' + JSON.stringify(enMbp));

const enTable = newPm("table");
// syllabic -le retains 'e'
assert.deepStrictEqual(enTable.map(x => x.v), ["E", "A", null, "E", "E"], 'table visemes: ' + JSON.stringify(enTable));

// --- Test 3: jm dual manifest load, per-lang:id caching, instant RU<->EN switch, lip-sync text ---
const fetchedUrls = [];
const lipInputs = [];
const mockNode = () => ({{
  gain: {{ value: 1, setTargetAtTime() {{}} }},
  frequency: {{ value: 0, setTargetAtTime() {{}} }},
  Q: {{ value: 0 }},
  threshold: {{ value: 0 }}, knee: {{ value: 0 }}, ratio: {{ value: 0 }},
  attack: {{ value: 0 }}, release: {{ value: 0 }},
  playbackRate: {{ value: 1 }},
  detune: {{ setValueAtTime() {{}} }},
  positionX: {{ setTargetAtTime() {{}} }}, positionY: {{ setTargetAtTime() {{}} }}, positionZ: {{ setTargetAtTime() {{}} }},
  connect(dst) {{ return dst; }},
  disconnect() {{}},
  start() {{}},
  stop() {{}},
}});
class MockAudioCtx {{
  constructor() {{ this.currentTime = 1.0; this.sampleRate = 24000; this.destination = mockNode(); }}
  createGain() {{ return mockNode(); }}
  createDynamicsCompressor() {{ return mockNode(); }}
  createBiquadFilter() {{ return mockNode(); }}
  createConvolver() {{ return mockNode(); }}
  createPanner() {{ return mockNode(); }}
  createDelay() {{ return mockNode(); }}
  createBufferSource() {{ return mockNode(); }}
  createBuffer() {{ return {{ getChannelData: () => new Float32Array(2400), sampleRate: 24000, duration: 1.5 }}; }}
  async decodeAudioData(ab) {{
    const tag = new TextDecoder().decode(ab);
    return {{ tag, duration: tag === 'EN_MP3' ? 2.1 : 1.7, sampleRate: 24000, getChannelData: () => new Float32Array(2400).fill(0.5) }};
  }}
  resume() {{}}
  suspend() {{}}
}}

global.window = {{
  AudioContext: MockAudioCtx,
  __hkLang: 'ru',
  __hkTr: (s) => (global.window.__hkLang === 'en' && s === 'Привет!' ? 'Hello!' : s),
  __hkTrEn: (s) => (s === 'Привет!' ? 'Hello!' : s),
}};
global.fetch = async (url) => {{
  fetchedUrls.push(url);
  if (url.endsWith('voice/manifest.json')) {{
    return {{ ok: true, json: async () => ({{ voice: 'ru_id', model: 's2.1-pro-free', lines: {{ p1: {{ hash: 'aaa', bytes: 100 }} }} }}) }};
  }}
  if (url.endsWith('voice_en/manifest.json')) {{
    return {{ ok: true, json: async () => ({{ voice: 'en_id', model: 's2.1-pro-free', lines: {{ p1: {{ hash: 'bbb', bytes: 120 }} }} }}) }};
  }}
  if (url.includes('voice_en/p1.mp3')) {{
    return {{ ok: true, arrayBuffer: async () => new TextEncoder().encode('EN_MP3').buffer }};
  }}
  if (url.includes('voice/p1.mp3')) {{
    return {{ ok: true, arrayBuffer: async () => new TextEncoder().encode('RU_MP3').buffer }};
  }}
  return {{ ok: false, status: 404 }};
}};

const jmFactory = new Function('gc', 'Kp', 'Om', 'kp', 'Am', 'vm', 'Qa', 'ta', 'Zm', {json.dumps(new_jm_src + '; return jm;')});
const realZm = (new Function({json.dumps(new_pm_src + new_zm_src + '; return Zm;')}) )();
const spyZm = (txt, buf) => {{ lipInputs.push({{ txt, tag: buf && buf.tag }}); return realZm(txt, buf); }};

const Jm = jmFactory(
  './assets/',
  {{ living: {{ rt: .5, damp: 3600, wet: .2, pre: .008 }} }},
  () => ({{}}),
  () => ({{ play() {{}} }}),
  () => ({{}}),
  () => ({{}}),
  {{ p1: ['[excited] Привет!', 'joy'] }},
  (g) => g.replace(/\\[[^\\]]*\\]\\s*/g, '').trim(),
  spyZm
);

(async () => {{
  const a = new Jm();
  await a.init();
  assert.strictEqual(a.voiceCounts.ru, 1);
  assert.strictEqual(a.voiceCounts.en, 1);
  assert.strictEqual(a.getActiveVoiceLang(), 'ru');

  // Speak in RU
  const r1 = await a.speak('p1');
  assert.strictEqual(r1.lang, 'ru');
  assert.strictEqual(r1.duration, 1.7);
  assert.strictEqual(lipInputs.at(-1).txt, 'Привет!');
  assert.strictEqual(lipInputs.at(-1).tag, 'RU_MP3');

  // Switch to EN while UI is STILL 'ru' -> must fetch voice_en and feed English text to Zm!
  a.setVoiceLang('en');
  assert.strictEqual(a.getActiveVoiceLang(), 'en');
  const r2 = await a.speak('p1');
  assert.strictEqual(r2.lang, 'en');
  assert.strictEqual(r2.duration, 2.1);
  assert.strictEqual(lipInputs.at(-1).txt, 'Hello!');
  assert.strictEqual(lipInputs.at(-1).tag, 'EN_MP3');

  // Switch back to RU -> cache hit, ZERO extra fetches!
  const fetchCountBefore = fetchedUrls.length;
  a.setVoiceLang('ru');
  const r3 = await a.speak('p1');
  assert.strictEqual(r3.lang, 'ru');
  assert.strictEqual(fetchedUrls.length, fetchCountBefore, 'Expected cache hit on ru:p1!');
  assert.ok(a.buffers.has('ru:p1') && a.buffers.has('en:p1'));

  // Verify voice card info formatting in both RU & EN UI
  const cardRu = a.getVoiceCardInfo('ru', 'auto');
  assert.strictEqual(cardRu.state, 'ok');
  assert.ok(cardRu.title.includes('Русский') && cardRu.body.includes('RU —') && cardRu.body.includes('EN —'));

  a.setVoiceLang('en');
  const cardEn = a.getVoiceCardInfo('en', 'auto');
  assert.strictEqual(cardEn.state, 'ok');
  assert.ok(cardEn.title.includes('English') && cardEn.title.includes('s2.1-pro-free') && cardEn.body.includes('offline'));

  console.log('[OK] All Node.js behavioral tests PASSED!');
}})().catch((err) => {{ console.error(err); process.exit(1); }});
'''

    res = subprocess.run(['node', '-e', node_test], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f'Node.js behavioral test FAILED:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}')
    print(res.stdout.strip())


if __name__ == '__main__':
    if '--check-assets' in sys.argv:
        info = validate_voice_en_dir()
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        _run_self_test()

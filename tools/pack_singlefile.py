#!/usr/bin/env python3
"""Pack the unpacked Haruko Waits repository into a standalone offline single-file HTML.

Usage:
    python tools/pack_singlefile.py [output_html_path]

Default output:
    dist/Haruko-Zhdet.html
"""

from __future__ import annotations

import base64
import mimetypes
import sys
from pathlib import Path

MIME_MAP = {
    ".glb": "model/gltf-binary",
    ".hkgi": "application/octet-stream",
    ".json": "application/json",
    ".mp3": "audio/mpeg",
    ".webp": "image/webp",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".wasm": "application/wasm",
}

NEUROHARUKO_SCRIPTS = (
    "core.js",
    "character.js",
    "prompt.js",
    "actions.js",
    "voice.js",
    "bridge-client.js",
    "chat-ui.js",
    "asr.js",
    "app.js",
)


def detect_mime(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in MIME_MAP:
        return MIME_MAP[ext]
    guessed, _ = mimetypes.guess_type(str(path))
    return guessed or "application/octet-stream"


def pack_singlefile(repo_root: Path, out_path: Path) -> None:
    style_css = (repo_root / "src" / "style.css").read_text("utf-8")
    chat_css = (repo_root / "src" / "neuroharuko" / "chat.css").read_text("utf-8")
    boot_js = (repo_root / "src" / "bootstrap.js").read_text("utf-8")
    main_js = (repo_root / "src" / "main.js").read_text("utf-8")
    neuroharuko_js = [
        (repo_root / "src" / "neuroharuko" / name).read_text("utf-8")
        for name in NEUROHARUKO_SCRIPTS
    ]
    assets_root = repo_root / "assets"

    asset_files = sorted(
        (p for p in assets_root.rglob("*") if p.is_file()),
        key=lambda p: p.relative_to(repo_root).as_posix(),
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(out_path.suffix + ".tmp")

    with tmp_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(
            '<!doctype html>\n'
            '<html lang="ru">\n'
            '<head>\n'
            '  <meta charset="utf-8">\n'
            '  <meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '  <title>Харуко ждёт</title>\n'
            '  <meta name="description" content="Психологическая аниме-история от первого лица">\n'
            '  <link rel="icon" href="data:image/svg+xml,<svg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 64 64\'><rect width=\'64\' height=\'64\' rx=\'16\' fill=\'%23ff8fb3\'/><path d=\'M32 50C10 36 12 16 24 16c5 0 8 4 8 7 0-3 3-7 8-7 12 0 14 20-8 34z\' fill=\'white\'/></svg>">\n'
            '  <style>'
        )
        f.write(style_css)
        f.write(chat_css)
        f.write(
            '</style>\n'
            '</head>\n'
            '<body>\n'
            '  <div id="app"></div>\n'
            '  <div class="loading">\n'
            '    <h2>Харуко ждёт</h2>\n'
            '    <div class="barline"><i></i></div>\n'
            '    <p>Открываем дверь…</p>\n'
            '  </div>\n'
            '<script>'
        )
        f.write(boot_js)
        f.write('</script>\n')

        for script in neuroharuko_js:
            f.write('<script>')
            f.write(script)
            f.write('</script>\n')

        for p in asset_files:
            rel = p.relative_to(repo_root).as_posix()
            mime = detect_mime(p)
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            f.write(f'<script type="text/plain" data-p="{rel}" data-t="{mime}">{b64}</script>\n')

        f.write('<script type="module">')
        f.write(main_js)
        f.write('</script>\n</body>\n</html>\n')

    tmp_path.replace(out_path)
    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"Packed {len(asset_files)} assets into {out_path} ({size_mb:.2f} MB)")


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else repo_root / "dist" / "Haruko-Zhdet.html"
    pack_singlefile(repo_root, out_path)


if __name__ == "__main__":
    main()

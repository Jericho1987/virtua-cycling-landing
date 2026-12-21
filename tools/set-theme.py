#!/usr/bin/env python3
"""Cambia (o rigenera) il tema di Virtua Cycling con un solo comando.

    python3 tools/set-theme.py rosa      # Giro d'Italia (default)
    python3 tools/set-theme.py giallo    # Tour de France
    python3 tools/set-theme.py rossa     # Vuelta a España
    python3 tools/set-theme.py           # rigenera solo gli asset derivati del tema attivo

Cosa fa:
  1. theme.css   -> attiva il blocco palette scelto e commenta gli altri
  2. icon.png, logo.png <- Icon/<Tema>/ (stesso logo dell'app per tutti i temi)
     images/shots/<nome>.png <- images/<Tema>/<nome>.png (vedi SHOTS; se manca, quella del Giro)
  3. asset derivati (servono alle pagine, non vanno modificati a mano):
     icon-192.png, logo-192.png, images/<nome>-400.webp, images/<nome>-800.webp
  4. images/og-image.jpg (anteprima social) da tools/og-template.html,
     se trova Chrome/Chromium/Firefox; altrimenti stampa un promemoria.

Richiede solo Python 3 + Pillow (pip install pillow).
"""
import os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES = {'rosa': ('Giro', 1), 'giallo': ('Tour', 2), 'rossa': ('Vuelta', 3)}
BROWSERS = [
    ('chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
    ('chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium'),
    ('firefox', '/Applications/Firefox.app/Contents/MacOS/firefox'),
]


def toggle_palette(active_index):
    """Lascia attivo solo il blocco PALETTE <active_index> in theme.css."""
    path = ROOT / 'theme.css'
    css = path.read_text()
    header = re.compile(r'/\* ═+\n\s+PALETTE (\d) — .*?═+\s*\*/', re.S)
    marks = list(header.finditer(css))
    if len(marks) != 3:
        sys.exit('theme.css: attesi 3 blocchi PALETTE, trovati %d' % len(marks))
    out = css[:marks[0].start()]
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(css)
        body = css[m.end():end].strip()
        if body.startswith('/*') and body.endswith('*/'):  # blocco oggi commentato
            body = body[2:-2].strip()
        if int(m.group(1)) != active_index:
            body = '/*\n%s\n*/' % body
        out += m.group(0) + '\n' + body + '\n\n'
    path.write_text(out.rstrip() + '\n')


# Schermate dell'app usate dal sito: images/<Tema>/<nome>.png. Se un tema non ha la sua versione si usa quella del Giro
# (le schermate vanno rifatte dall'app con quel tema attivo: dim_app_config.active_theme_id).
SHOTS = ['hero-1', 'hero-2', 'hero-3', 'feat-tappa', 'feat-scout', 'feat-video', 'feat-sfide', 'feat-avatar']


def copy_theme_assets(folder):
    for name in ('icon.png', 'logo.png'):
        src = ROOT / 'Icon' / folder / name
        if not src.exists():
            sys.exit('manca %s' % src.relative_to(ROOT))
        shutil.copyfile(src, ROOT / name)
    for name in SHOTS:
        src = ROOT / 'images' / folder / (name + '.png')
        if not src.exists():
            src = ROOT / 'images' / 'Giro' / (name + '.png')
            print('  %s: manca la versione %s, uso quella del Giro' % (name, folder))
        shutil.copyfile(src, ROOT / 'images' / 'shots' / (name + '.png'))


def build_derived():
    from PIL import Image
    icon = Image.open(ROOT / 'icon.png').convert('RGBA')
    icon.resize((192, 192), Image.LANCZOS).save(ROOT / 'icon-192.png', optimize=True)
    logo = Image.open(ROOT / 'logo.png').convert('RGBA')
    logo.resize((192, 192), Image.LANCZOS).save(ROOT / 'logo-192.png', optimize=True)
    for name in SHOTS:
        im = Image.open(ROOT / 'images' / 'shots' / (name + '.png')).convert('RGB')
        for w in (400, 800):
            h = round(im.height * w / im.width)
            im.resize((w, h), Image.LANCZOS).save(
                ROOT / 'images' / ('%s-%d.webp' % (name, w)), quality=82, method=6)


def build_og():
    from PIL import Image
    tpl = ROOT / 'tools' / 'og-template.html'
    tmp_html = ROOT / '_og.html'  # deve stare in root per i percorsi relativi
    shutil.copyfile(tpl, tmp_html)
    png = Path(tempfile.mkdtemp()) / 'og.png'
    try:
        for kind, exe in BROWSERS:
            if not os.path.exists(exe):
                continue
            if kind == 'chrome':
                cmd = [exe, '--headless=new', '--hide-scrollbars', '--force-device-scale-factor=1',
                       '--virtual-time-budget=6000', '--window-size=1200,630',
                       '--screenshot=%s' % png, 'file://%s' % tmp_html]
            else:
                profile = tempfile.mkdtemp()
                cmd = [exe, '--headless', '--no-remote', '--profile', profile,
                       '--screenshot', str(png), '--window-size=1200,630', 'file://%s' % tmp_html]
            subprocess.run(cmd, capture_output=True, timeout=90)
            if png.exists():
                Image.open(png).convert('RGB').save(
                    ROOT / 'images' / 'og-image.jpg', quality=88, optimize=True, progressive=True)
                return True
    finally:
        tmp_html.unlink(missing_ok=True)
    return False


def main():
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else None
    if arg:
        if arg not in THEMES:
            sys.exit('tema sconosciuto "%s": usa %s' % (arg, ' | '.join(THEMES)))
        folder, idx = THEMES[arg]
        toggle_palette(idx)
        copy_theme_assets(folder)
        print('tema %s attivato (theme.css, icon.png, logo.png, schermate)' % arg)
    build_derived()
    print('asset derivati generati (icon-192.png, logo-192.png, schermate -400/-800.webp)')
    if build_og():
        print('images/og-image.jpg rigenerata')
    else:
        print('ATTENZIONE: nessun browser trovato, rigenera a mano images/og-image.jpg '
              '(vedi tools/og-template.html)')


if __name__ == '__main__':
    main()

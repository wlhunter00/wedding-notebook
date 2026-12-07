"""Prepare the same production build for a GitHub Pages project subpath."""
from pathlib import Path
import re
import shutil

ROOT=Path(__file__).parent
SOURCE=ROOT/'dist'
OUTPUT=ROOT/'docs'
BASE='/wedding-notebook'


def prefix(text):
    # Only root-relative quoted paths; absolute citations and fragment-only
    # links stay exactly as supplied. Includes HTML, JS fetches and JSON URLs.
    return re.sub(r'''(["'])(/(?!/)[^"'<>]*)(\1)''',
                  lambda m: m[1]+BASE+m[2]+m[3], text)


if __name__=='__main__':
    if not (SOURCE/'index.html').is_file():
        raise SystemExit('Run python build.py first.')
    shutil.copytree(SOURCE,OUTPUT,dirs_exist_ok=True)
    for stale in OUTPUT.rglob('index.html'):
        if not (SOURCE/stale.relative_to(OUTPUT)).exists():
            stale.unlink()
    for source in SOURCE.rglob('*'):
        if source.is_file() and source.suffix in {'.html','.css','.js','.json','.svg'}:
            (OUTPUT/source.relative_to(SOURCE)).write_text(prefix(source.read_text()))
    (OUTPUT/'.nojekyll').write_text('')
    print(f'Prepared GitHub Pages at {OUTPUT} with base {BASE}/')

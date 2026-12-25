#!/usr/bin/env python3
"""Check that every path cited in the agent documentation exists.

Usage: python3 docs/scripts/check_paths.py [--skipped] [file.md ...]
With no files, checks AGENTS.md, docs/spec.md and docs/specs/*.md. Exits 1 if a path is missing.

It checks relative Markdown links, and any `code span` that looks like a path: it has a slash, and either starts with
a top-level folder of the repo or ends in a file extension. Asset paths written the way manifests write them
(`web/static/...`) are looked up in addons/ and odoo/addons/. Fenced code blocks, URLs, routes (`/shop`), globs and
<placeholders> can't be checked; --skipped lists the globs and placeholders.

Matching is case-sensitive, even on a Mac, because it compares against git's file list.
"""
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
LOCAL = {'.odoo-data', '.venv'}  # created by the setup, so git doesn't list them
EXTENSION = re.compile(r'\.(py|js|ts|xml|csv|scss|css|md|txt|json|po|pot|html|conf|toml|cfg|rng|svg|png|jpg|sql|sh)$')
FENCE = re.compile(r'^\s*(```|~~~)')
SPAN = re.compile(r'(`+)(.+?)\1')
LINK = re.compile(r'\]\(([^)\s]+)\)')


def known_paths():
    """Return every file git knows or would add, plus all their parent folders."""
    output = subprocess.run(
        ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
        cwd=ROOT, check=True, capture_output=True, text=True, encoding='utf-8',
    ).stdout
    files = {name for name in output.split('\0') if name}
    folders = set()
    for name in files:
        while name := posixpath.dirname(name):
            if name in folders:
                break
            folders.add(name)
    return files, folders


def main():
    arguments = sys.argv[1:]
    show_skipped = '--skipped' in arguments
    names = [name for name in arguments if name != '--skipped']
    docs = [Path(name).resolve() for name in names] or [
        ROOT / 'AGENTS.md', ROOT / 'docs/spec.md', *sorted((ROOT / 'docs/specs').glob('*.md'))]
    files, folders = known_paths()
    top_level = {folder for folder in folders if '/' not in folder}

    def exists(path):
        clean = posixpath.normpath(path)
        if path.endswith('/'):
            return clean in folders
        return clean in files or clean in folders

    missing, skipped, total = [], [], 0
    for doc in docs:
        label = posixpath.relpath(doc.as_posix(), ROOT.as_posix())
        if not doc.is_file():
            missing.append(f'{label}: the document itself is missing')
            continue
        cited, fenced = 0, False
        for number, line in enumerate(doc.read_text(encoding='utf-8').splitlines(), 1):
            if FENCE.match(line):
                fenced = not fenced
                continue
            if fenced:
                continue
            where = f'{label}:{number}'
            for _, span in SPAN.findall(line):
                path = span.strip()
                first = path.split('/')[0]
                if ('/' not in path or re.search(r'\s|://', path) or path.startswith(('/', '-'))
                        or first in LOCAL or not (first in top_level or EXTENSION.search(path))):
                    continue
                if re.search(r'[*<>{}]|\.\.\.', path):
                    skipped.append(f'{where}: {path}')
                    continue
                cited += 1
                if not (exists(path) or '/static/' in path
                        and (exists(f'addons/{path}') or exists(f'odoo/addons/{path}'))):
                    missing.append(f'{where}: {path}')
            for target in LINK.findall(SPAN.sub('', line)):
                target = unquote(target.split('#')[0])
                if not target or re.match(r'[a-z]+:', target):
                    continue
                cited += 1
                path = posixpath.normpath(posixpath.join(posixpath.dirname(label), target))
                if not exists(path):
                    missing.append(f'{where}: link to {target}')
        print(f'{label}: {cited} paths')
        if not cited:
            missing.append(f'{label}: cites no paths')
        total += cited
    if show_skipped:
        print('\nSkipped (globs and placeholders):', *skipped, sep='\n  ')
    if missing:
        print(f'\n{len(missing)} problems:', *missing, sep='\n  ')
        sys.exit(1)
    print(f'\nAll {total} cited paths exist ({len(skipped)} globs and placeholders skipped).')


if __name__ == '__main__':
    main()

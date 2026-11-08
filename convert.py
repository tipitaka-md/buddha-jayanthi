# /// script
# requires-python = ">=3.9, <3.14"
# dependencies = [
#     "aksharamukha",
# ]
# ///
"""
Deterministic Buddha Jayanthi Tipiṭaka & Aṭṭhakathā JSON to Markdown Converter.

Transliterates Pāḷi text from Sinhala script to IAST Pali Roman using Aksharamukha.
Designed to be run repeatedly whenever the upstream repository (pathnirvana/tipitaka.lk) updates.

Features:
- Deterministic output (byte-identical Markdown on identical input).
- SHA-256 manifest caching for incremental updates.
- Built-in upstream git synchronization (--sync).
- Multiprocess parallel execution.
"""

import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed

# Suppress library regex escape warnings from older dependencies
warnings.filterwarnings('ignore', category=SyntaxWarning)

from aksharamukha import transliterate

DEFAULT_UPSTREAM_URL = "https://github.com/pathnirvana/tipitaka.lk.git"
DEFAULT_UPSTREAM_DIR = ".cache/tipitaka.lk"
MANIFEST_FILE = ".cache/manifest.json"

def compute_sha256(filepath):
    """Compute SHA-256 hash of a file deterministically."""
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()

def sync_upstream_repo(repo_url, target_dir):
    """Clone or pull latest master from upstream Git repository."""
    os.makedirs(os.path.dirname(os.path.abspath(target_dir)), exist_ok=True)
    if os.path.exists(os.path.join(target_dir, '.git')):
        print(f"Syncing existing upstream repo at {target_dir}...")
        subprocess.run(["git", "-C", target_dir, "fetch", "origin", "master"], check=True)
        subprocess.run(["git", "-C", target_dir, "checkout", "master"], check=True)
        subprocess.run(["git", "-C", target_dir, "pull", "--ff-only", "origin", "master"], check=True)
    else:
        print(f"Cloning upstream repo from {repo_url} into {target_dir}...")
        subprocess.run(["git", "clone", "--depth", "1", repo_url, target_dir], check=True)

    git_hash = subprocess.check_output(
        ["git", "-C", target_dir, "rev-parse", "HEAD"], text=True
    ).strip()
    print(f"Upstream is at commit: {git_hash}")
    return git_hash

def get_rel_path(filename):
    """Map JSON filename to collection/nikāya destination folder."""
    bn = os.path.basename(filename)
    if bn.endswith('.json'):
        bn = bn[:-5]
    if bn.startswith('atta-'):
        parts = bn.split('-')
        sub = parts[1]  # dn, mn, sn, an, kn, vp, ap
        if sub == 'vp':
            return os.path.join('atthakatha', 'vinaya', f'{bn}.md')
        elif sub == 'ap':
            return os.path.join('atthakatha', 'abhidhamma', f'{bn}.md')
        else:
            return os.path.join('atthakatha', sub, f'{bn}.md')
    elif bn.startswith('vp-'):
        return os.path.join('vinaya', f'{bn}.md')
    elif bn.startswith('ap-'):
        return os.path.join('abhidhamma', f'{bn}.md')
    elif bn.startswith('anya-'):
        return os.path.join('anya', f'{bn}.md')
    elif bn.startswith(('dn-', 'mn-', 'sn-', 'an-', 'kn-')):
        sub = bn.split('-')[0]
        return os.path.join('sutta', sub, f'{bn}.md')
    else:
        return os.path.join('misc', f'{bn}.md')

def translit_pali(text, target='IASTPali'):
    """Transliterate Sinhala Pāḷi to target Roman script deterministically."""
    if not text:
        return ''
    # Normalize middle dot abbreviations (e.g. saṃ· ni· -> saṃ. ni.)
    text = text.replace('·', '.')
    return transliterate.process(
        'Sinhala',
        target,
        text,
        pre_options=['SinhalaPali'],
        post_options=['capitalizeSentence']
    )

def get_breadcrumbs(key, tree):
    """Retrieve navigation lineage deterministically from tree.json."""
    crumbs = []
    curr = key
    while curr and curr != 'root' and curr in tree:
        node = tree[curr]
        crumbs.append((curr, node[0], node[1]))
        curr = node[4] if len(node) > 4 else None
    return list(reversed(crumbs))

def convert_single_file(json_path, tree, output_root, target='IASTPali'):
    """Convert a single BJT JSON file to deterministic Markdown."""
    rel_path = get_rel_path(json_path)
    out_path = os.path.join(output_root, rel_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    file_key = data.get('filename') or os.path.basename(json_path)[:-5]
    book_id = data.get('bookId')
    collection = data.get('collection')

    crumbs = get_breadcrumbs(file_key, tree) if tree else []
    tree_node = tree.get(file_key) if tree else None
    pali_title = translit_pali(tree_node[0], target) if tree_node else file_key
    crumb_strs = [translit_pali(c[1], target) for c in crumbs[:-1]] if crumbs else []

    lines = []
    # Front / Header
    lines.append(f'# {pali_title}\n')
    if crumb_strs:
        lines.append(f'**{" / ".join(crumb_strs)}**\n')

    lines.append(f'> **Source:** Buddha Jayanthi Tripitaka (`{os.path.basename(json_path)}`)')
    if book_id is not None:
        lines.append(f'> **BJT Book:** Vol. {book_id}')
    if collection:
        lines.append(f'> **Collection:** {collection}')
    lines.append('\n---\n')

    all_footnotes = []

    pages = sorted(data.get('pages', []), key=lambda p: p.get('pageNum', 0))

    for page in pages:
        pnum = page.get('pageNum')
        pali = page.get('pali', {})
        entries = pali.get('entries', [])
        footnotes = pali.get('footnotes', [])

        lines.append(f'\n<!-- BJT Page {pnum} -->\n<a id="page-{pnum}"></a>\n')
        lines.append(f'##### *[BJT Page {pnum}]*\n')

        fn_keys = []
        for i, fn in enumerate(footnotes):
            raw_fn = fn.get('text', '')
            t_fn = translit_pali(raw_fn, target)
            m = re.match(r'^([0-9a-zA-Z*†]+)[\.\s]\s*(.*)', t_fn)
            if m:
                k, v = m.groups()
                fn_keys.append((k, v.strip()))
            else:
                fn_keys.append((str(i + 1), t_fn.strip()))

        for entry in entries:
            etype = entry.get('type')
            raw = entry.get('text', '')
            lvl = entry.get('level')

            # Replace footnote markers: {1} -> [^p{pnum}-1], {*} -> [^p{pnum}-star]
            def fn_ref_sub(match):
                raw_ref = match.group(1)
                safe_ref = 'star' if raw_ref == '*' else ('dagger' if raw_ref == '†' else raw_ref)
                return f'[^p{pnum}-{safe_ref}]'

            raw = re.sub(r'\{([^}]+)\}', fn_ref_sub, raw)
            t_text = translit_pali(raw, target)

            if etype == 'heading':
                h_level = 6 - lvl if lvl else 3
                hashes = '#' * max(2, min(6, h_level))
                lines.append(f'{hashes} {t_text}\n')
            elif etype == 'centered':
                lines.append(f'<p align="center">{t_text}</p>\n')
            elif etype == 'gatha':
                gatha_lines = [l.strip() for l in t_text.split('\n') if l.strip()]
                lines.append('  \n'.join(gatha_lines) + '\n')
            else:  # paragraph, unindented, etc.
                lines.append(f'{t_text}\n')

        # Store footnotes for this page
        for k, v in fn_keys:
            safe_k = 'star' if k == '*' else ('dagger' if k == '†' else k)
            all_footnotes.append((f'p{pnum}-{safe_k}', v))

    # Append all footnotes deterministically at the end of the document
    if all_footnotes:
        lines.append('\n---\n\n## Footnotes\n')
        for fn_id, fn_text in all_footnotes:
            lines.append(f'[^{fn_id}]: {fn_text}')
        lines.append('')

    content = '\n'.join(lines)
    with open(out_path, 'w', encoding='utf-8', newline='\n') as out_f:
        out_f.write(content)

    return rel_path, len(pages), sum(len(p.get('pali', {}).get('entries', [])) for p in pages)

def worker_task(args):
    json_path, tree, output_root, target = args
    return convert_single_file(json_path, tree, output_root, target)

def load_manifest(manifest_path):
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_manifest(manifest_path, manifest_data):
    os.makedirs(os.path.dirname(os.path.abspath(manifest_path)), exist_ok=True)
    with open(manifest_path, 'w', encoding='utf-8') as f:
        json.dump(manifest_data, f, indent=2, sort_keys=True)

def main():
    parser = argparse.ArgumentParser(
        description='Deterministic converter: Buddha Jayanthi Tipitaka JSON -> IAST Pali Roman Markdown'
    )
    parser.add_argument('--sync', action='store_true', help='Sync/pull latest master from upstream Git repository')
    parser.add_argument('--upstream-repo', default=DEFAULT_UPSTREAM_URL, help='Upstream git repository URL')
    parser.add_argument('--upstream-dir', default=DEFAULT_UPSTREAM_DIR, help='Local directory for upstream repository')
    parser.add_argument('--source', default=None, help='Explicit path to text JSON directory (defaults to upstream-dir/public/static/text)')
    parser.add_argument('--tree', default=None, help='Explicit path to tree.json (defaults to upstream-dir/public/static/data/tree.json)')
    parser.add_argument('--output', default='.', help='Output directory for generated markdown files')
    parser.add_argument('--target', default='IASTPali', help='Target transliteration script (default: IASTPali)')
    parser.add_argument('--force', action='store_true', help='Force full rebuild, ignoring SHA-256 cache')
    parser.add_argument('--manifest', default=MANIFEST_FILE, help='Path to manifest cache file')
    parser.add_argument('--workers', type=int, default=os.cpu_count() or 4, help='Number of parallel workers')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of files to process')

    args = parser.parse_args()

    upstream_commit = None
    if args.sync or not os.path.exists(args.upstream_dir):
        upstream_commit = sync_upstream_repo(args.upstream_repo, args.upstream_dir)

    source_dir = args.source or os.path.join(args.upstream_dir, 'public', 'static', 'text')
    tree_path = args.tree or os.path.join(args.upstream_dir, 'public', 'static', 'data', 'tree.json')

    # Fallback to /tmp/tipitaka.lk if upstream-dir not yet set and /tmp exists
    if not os.path.exists(source_dir) and os.path.exists('/tmp/tipitaka.lk/public/static/text'):
        source_dir = '/tmp/tipitaka.lk/public/static/text'
        tree_path = '/tmp/tipitaka.lk/public/static/data/tree.json'

    if not os.path.exists(source_dir):
        print(f"Error: Source directory {source_dir} not found. Run with --sync or provide --source.")
        sys.exit(1)

    files = sorted(glob.glob(os.path.join(source_dir, '*.json')))
    if not files:
        print(f"Error: No JSON files found in {source_dir}.")
        sys.exit(1)

    if args.limit:
        files = files[:args.limit]

    manifest = load_manifest(args.manifest)
    cached_files = manifest.get('files', {})

    # Detect changed files
    to_process = []
    current_hashes = {}
    for f in files:
        bn = os.path.basename(f)
        h = compute_sha256(f)
        current_hashes[bn] = h
        if args.force or bn not in cached_files or cached_files[bn].get('sha256') != h:
            to_process.append(f)

    if not to_process:
        print(f"All {len(files)} files are up to date with upstream. Nothing to convert.")
        return

    print(f"Found {len(to_process)} / {len(files)} files requiring conversion (force={args.force}).")

    tree = {}
    if os.path.exists(tree_path):
        with open(tree_path, 'r', encoding='utf-8') as f:
            tree = json.load(f)
        print(f"Loaded tree metadata with {len(tree)} nodes.")

    t0 = time.time()
    tasks = [(f, tree, args.output, args.target) for f in to_process]
    total_pages = 0
    total_entries = 0

    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(worker_task, t): t[0] for t in tasks}
        completed = 0
        for fut in as_completed(futures):
            completed += 1
            rel_path, p_count, e_count = fut.result()
            total_pages += p_count
            total_entries += e_count
            if completed % 25 == 0 or completed == len(to_process):
                elapsed = time.time() - t0
                print(f"[{completed}/{len(to_process)}] ({elapsed:.1f}s) Converted {rel_path} ({p_count} pages, {e_count} entries)")

    # Update manifest
    for f in to_process:
        bn = os.path.basename(f)
        cached_files[bn] = {
            'sha256': current_hashes[bn],
            'output': get_rel_path(f),
            'updated_at': int(time.time()),
        }

    manifest['files'] = cached_files
    if upstream_commit:
        manifest['upstream_commit'] = upstream_commit
    manifest['last_run'] = int(time.time())
    manifest['target'] = args.target

    save_manifest(args.manifest, manifest)

    total_time = time.time() - t0
    print(f"\nSuccessfully converted {len(to_process)} files in {total_time:.2f}s.")
    print(f"Total pages processed: {total_pages}, entries processed: {total_entries}")
    print(f"Manifest cache updated at {args.manifest}.")

if __name__ == '__main__':
    main()

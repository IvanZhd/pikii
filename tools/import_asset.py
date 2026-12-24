"""Import images into the deck project's LeoDoc asset library: import_asset.py SOURCE.leodoc.md IMAGE...
An asset is addressed by its SHA-256, so a regenerated image gets a new address. deck/assets/assets.json
remembers each image's last address; the source's references to the old address are rewritten."""
import base64, json, os, subprocess, sys

CORE = os.path.expanduser('~/Repo/leodoc/target/release/leodoc-core')
src = os.path.abspath(sys.argv[1])
index_path = os.path.join(os.path.dirname(src), 'assets', 'assets.json')
index = json.load(open(index_path)) if os.path.exists(index_path) else {}
text = open(src, encoding='utf-8').read()
for path in sys.argv[2:]:
    params = {"source_path": src, "name": os.path.basename(path),
              "bytes_base64": base64.b64encode(open(path, 'rb').read()).decode()}
    line = json.dumps({"id": 1, "operation": "asset_import", "params": params}) + '\n'
    r = json.loads(subprocess.run([CORE], input=line.encode(), capture_output=True).stdout.decode().splitlines()[0])
    if r['error']:
        sys.exit(f"{path}: {r['error']}")
    key, new = os.path.relpath(os.path.abspath(path), os.path.dirname(src)), r['result']['sha256']
    old = index.get(key)
    if old and old != new:
        text = text.replace(f'asset:{old}', f'asset:{new}')
    index[key] = new
    print(f'asset:{new}  {key}' + ('  (relinked)' if old and old != new else ''))
json.dump(index, open(index_path, 'w'), indent=1, sort_keys=True)
open(src, 'w', encoding='utf-8').write(text)

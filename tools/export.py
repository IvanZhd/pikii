"""Export a native LeoDoc source through leodoc-core: export.py SRC OUT_BASE FORMAT..."""
import json, os, subprocess, sys

CORE = os.path.expanduser('~/Repo/leodoc/target/release/leodoc-core')


def call(op, params):
    line = json.dumps({"id": 1, "operation": op, "params": params}) + '\n'
    out = subprocess.run([CORE], input=line.encode(), capture_output=True).stdout.decode()
    return json.loads(out.splitlines()[0])


src_path, out_base, *formats = sys.argv[1:]
source = open(src_path, encoding='utf-8').read()
failed = False
# Export inside the project: LeoDoc indexes these versions and retires old ones itself
# (exports to folders outside the project count as loose, stay protected and fill the allowance).
for fmt in formats:
    dest = os.path.abspath(f'{out_base}.{fmt}')
    src = os.path.abspath(src_path)
    r = call('export', {"destination": dest, "expected": call('stamp', {"path": dest})['result'],
                        "format": fmt, "source": source, "source_path": src,
                        "source_stamp": call('stamp', {"path": src})['result']})
    failed |= bool(r['error'])
    print(fmt, r['error'] or r['result']['bytes'])
sys.exit(failed)

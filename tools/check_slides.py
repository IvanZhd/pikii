"""Export each slide of a native LeoDoc presentation alone; list the slides that fail."""
import os, re, shutil, subprocess, sys

src = open(sys.argv[1], encoding='utf-8').read()
end = src.index('\n---\n', 4) + 5
head, body = src[:end], src[end:]
slides = re.split(r'(?m)^(?=# )', body)
slides = [s for s in slides if s.strip()]
tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'export.py')
# Slide sources sit beside the deck so its project fonts resolve; outputs stay inside the project
# (build/check/) so LeoDoc retires their old versions instead of protecting them as loose files.
deck_dir = os.path.dirname(os.path.abspath(sys.argv[1]))
tmp = os.path.join(deck_dir, 'build', 'check')
shutil.rmtree(tmp, ignore_errors=True)  # previous check renders are disposable; LeoDoc refuses unindexed destinations
os.makedirs(tmp, exist_ok=True)
for i, s in enumerate(slides, 1):
    path = os.path.join(deck_dir, f'.check-{i}.leodoc.md')
    open(path, 'w', encoding='utf-8').write(head + s)
    r = subprocess.run([sys.executable, '-I', tool, path, os.path.join(tmp, f's{i}'), 'pdf'],
                       capture_output=True, text=True)
    os.remove(path)
    if r.returncode:
        print(i, s.splitlines()[0], '::', r.stdout.strip()[:160])
print(len(slides), 'slides checked')

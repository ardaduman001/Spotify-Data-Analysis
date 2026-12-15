"""Run in order. Stop immediately if a check fails."""
import subprocess
import sys
from pathlib import Path
root = Path(__file__).resolve().parent
# Pin the data snapshot so the report and the demo stay reproducible.
from hashlib import sha256
from urllib.request import urlopen

url = "https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2020/2020-01-21/spotify_songs.csv"
expected = "9902920cfe4940f0914ebb6716801a42f7f19ac88fbd6693eaae7e2822b16845"
csv = root / "raw.csv"
if csv.exists():
    content = csv.read_bytes()
else:
    print("Downloading the TidyTuesday snapshot...", flush=True)
    with urlopen(url, timeout=60) as response:
        content = response.read()
if sha256(content).hexdigest() != expected:
    raise ValueError("CSV checksum mismatch. Check the source snapshot before proceeding.")
if not csv.exists():
    csv.write_bytes(content)

for script in ('clean.py','subset.py','dashboard.py'):
    print('Starting', script, flush=True)
    subprocess.run([sys.executable,str(root/script)],check=True)
print('Completed successfully. Open', root/'index.html')

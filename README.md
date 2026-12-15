# COE203 · Spotify playlist analysis

Are more danceable tracks more popular? Across 28,356 unique tracks, Pearson’s r is 0.0466. The relationship is very weak.

[Cleaning report](CLEANING.md) · [Pandas pipeline](clean.py) · [Parquet query](subset.py) · [Dashboard code](dashboard.py)

## Offline demo

Download and extract the repository. Open **Present.html** for the code walkthrough or **index.html** for the dashboard. No server or login is needed. Dashboard opens first. Pipeline shows the source, raw examples, ten decisions, SQLite, Parquet and charts. Present starts a four-screen English walkthrough for a two-minute talk. Use the arrow keys or buttons. Escape returns to the dashboard. Filter changes trigger a temporary in-app notification.

## Rebuild from the original CSV

Use Python 3.9 to 3.12 in this folder. The first build needs internet access. For offline data processing, copy the original raw.csv into this folder before running the script. The repository includes the rendered HTML pages and cleaning report. The build recreates the database, Parquet file, audit log and filtered CSV locally.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 run.py
```

On Windows activate with .venv\Scripts\activate instead. Refresh the browser after rebuilding.

1. clean.py reads raw.csv and writes CLEANING.md, audit.json, tracks.parquet and music.db. Rebuilding replaces generated tables.
2. subset.py independently uses PyArrow projection and filters to write subset.csv.
3. dashboard.py queries SQLite and renders Matplotlib charts into index.html. The browser switches between precomputed results. It does not need live database access.

The example counts in the explanatory text refer to this exact snapshot. Review that text before replacing the input. Python loops run scripts, render figures or format the report. Data transformations use pandas operations.

## Source and limits

[Spotify Songs, TidyTuesday 2020-01-21](https://github.com/rfordatascience/tidytuesday/tree/master/data/2020/2020-01-21), collected via spotifyr. [Original CSV](https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2020/2020-01-21/spotify_songs.csv). The first run downloads raw.csv and verifies its SHA-256 checksum. No synthetic errors were introduced.

The data covers selected playlists. Multiple IDs can represent related versions. Playlist genre is contextual. Popularity scores describe this historical sample. These comparisons cannot establish causation.

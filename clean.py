"""Build the audit log directly from executable cleaning blocks."""
from pathlib import Path
import sqlite3
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent
steps = []
def record(title, reason, count, unit):
    steps.append(dict(title=title, reason=reason, count=int(count), unit=unit))

# STEP
d = pd.read_csv(ROOT/'raw.csv', keep_default_na=False)
names = ['track_name','track_artist','track_album_name']
missing = d[names].eq('NA').all(axis=1)
d.loc[missing,names] = pd.NA
record('Missing credits', 'NA appears in all three credit fields together. Treat this combination as unknown so NA cannot rank as an artist. Keep the audio measurements.', missing.sum(), 'rows with missing credits')

# STEP
fields = ['playlist_name','track_album_name']
before = d[fields].copy()
def remove_hidden(s):
    return s.str.replace(r'[\u200b\ufeff]', '', regex=True)
d[fields] = before.apply(remove_hidden)
changed = before.fillna('').ne(d[fields].fillna(''))
record('Invisible characters', 'Zero-width spaces and byte order marks can split identical search terms. Remove only these two characters and preserve accents and emoji.', changed.sum().sum(), 'text cells changed')

# STEP
s = d.playlist_name
d['playlist_name'] = s.str.replace(r'\s+', ' ', regex=True).str.strip()
record('Playlist spacing', 'Repeated spaces interfere with text searches. Collapse whitespace in display names while keeping playlist IDs as the keys.', s.ne(d.playlist_name).sum(), 'labels standardized')

# STEP
date = d.track_album_release_date
d['precision'] = date.str.len().map({4:'year',7:'month',10:'day'})
assert d.precision.notna().all()
d['year'] = pd.to_datetime(date, format='mixed', errors='raise').dt.year
record('Partial release dates', '1,855 entries give only a year and 31 give a year and month. A January spike would be artificial. Store the source precision and extract only the shared year.', date.str.len().lt(10).sum(), 'partial dates')

# STEP
zero = d.tempo.eq(0)
d.loc[zero,'tempo'] = float('nan')
record('Unknown tempo', 'The four-second recording has no usable BPM estimate. A zero would drag down the average tempo. Keep this recording with a null tempo.', zero.sum(), 'tempo set to null')

# STEP
d['seconds'] = d.duration_ms.div(1000)
d['short_clip'] = d.seconds.lt(30)
record('Very short recordings', 'Milliseconds are easy to misread. Convert to seconds and flag recordings below 30 seconds. Keep them in the main sample and test the cutoff separately.', d.short_clip.sum(), 'short recordings')

# STEP
assert d.track_popularity.between(0,100).all()
assert d.danceability.between(0,1).all()
d['zero_score'] = d.track_popularity.eq(0)
record('Zero popularity', 'Zero is within the score range. Removing these observations could favor popular tracks. Flag them and repeat the analysis without them.', d.zero_score.sum(), 'zero-score rows kept')

# STEP
keys = ['track_id','playlist_id']
tags = d[keys + ['playlist_genre','playlist_subgenre']].drop_duplicates()
links = d[keys].drop_duplicates()
record('Repeated playlist membership', 'A playlist can carry several labels. Counting every row inflates membership. Keep one link per track and playlist, with every distinct label in a separate table.', len(d)-len(links), 'extra links avoided')

# STEP
genres = tags.groupby('track_id').playlist_genre.nunique()
lists = links.groupby('track_id').size()
record('Overlapping genres', 'Playlist genre describes context. Selecting the first label would hide crossovers. Count distinct genres and retain all labels for filtering.', genres.gt(1).sum(), 'tracks in multiple genres')

# STEP
audio = d.drop(columns=d.filter(regex='^playlist_').columns)
checks = audio.groupby('track_id').nunique(dropna=False)
assert checks.le(1).all().all()
tracks = audio.drop_duplicates('track_id').copy()
tracks['playlists'] = tracks.track_id.map(lists)
tracks['genres'] = tracks.track_id.map(genres)
record('One vote per track', 'Frequent playlist appearances would overweight a track. Check that all track-level values agree first. Stop on conflicts and keep distinct IDs even for matching titles.', len(d)-len(tracks), 'extra observations excluded')

tracks.to_parquet(ROOT/'tracks.parquet',index=False)
with sqlite3.connect(ROOT/'music.db') as db:
    tracks.to_sql('tracks', db, if_exists='replace',index=False)
    links.to_sql('membership',db,if_exists='replace',index=False)
    tags.to_sql('tags',db,if_exists='replace',index=False)
    d[['playlist_id','playlist_name']].drop_duplicates().to_sql(
        'playlists',db,if_exists='replace',index=False)
    db.execute('CREATE UNIQUE INDEX track_key ON tracks(track_id)')
    db.execute('CREATE UNIQUE INDEX link_key ON membership(track_id,playlist_id)')
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'

blocks = Path(__file__).read_text().split('\n# STEP\n')[1:]
report = '# Cleaning report\n\n[Source: TidyTuesday, January 2020](https://github.com/rfordatascience/tidytuesday/tree/master/data/2020/2020-01-21)\n\nCounts overlap. Only the last step reduces the main sample.\n'
for num, (step, block) in enumerate(zip(steps, blocks),1):
    step['code'] = block.split('\nrecord(')[0]
    report += f"\n## {num}. {step['title']}\n\n{step['reason']}\n\n{step['count']:,} {step['unit']}\n\n```python\n{step['code']}\n```\n"
report += f'\nSQLite and Parquet contain {len(tracks):,} tracks. SQLite retains {len(links):,} memberships and {len(tags):,} label associations.\n'
(ROOT/'CLEANING.md').write_text(report)
(ROOT/'audit.json').write_text(json.dumps(steps,indent=2))
print(report.splitlines()[-1])

# Cleaning report

[Source: TidyTuesday, January 2020](https://github.com/rfordatascience/tidytuesday/tree/master/data/2020/2020-01-21)

Counts overlap. Only the last step reduces the main sample.

## 1. Missing credits

NA appears in all three credit fields together. Treat this combination as unknown so NA cannot rank as an artist. Keep the audio measurements.

5 rows with missing credits

```python
d = pd.read_csv(ROOT/'raw.csv', keep_default_na=False)
names = ['track_name','track_artist','track_album_name']
missing = d[names].eq('NA').all(axis=1)
d.loc[missing,names] = pd.NA
```

## 2. Invisible characters

Zero-width spaces and byte order marks can split identical search terms. Remove only these two characters and preserve accents and emoji.

339 text cells changed

```python
fields = ['playlist_name','track_album_name']
before = d[fields].copy()
def remove_hidden(s):
    return s.str.replace(r'[\u200b\ufeff]', '', regex=True)
d[fields] = before.apply(remove_hidden)
changed = before.fillna('').ne(d[fields].fillna(''))
```

## 3. Playlist spacing

Repeated spaces interfere with text searches. Collapse whitespace in display names while keeping playlist IDs as the keys.

1,257 labels standardized

```python
s = d.playlist_name
d['playlist_name'] = s.str.replace(r'\s+', ' ', regex=True).str.strip()
```

## 4. Partial release dates

1,855 entries give only a year and 31 give a year and month. A January spike would be artificial. Store the source precision and extract only the shared year.

1,886 partial dates

```python
date = d.track_album_release_date
d['precision'] = date.str.len().map({4:'year',7:'month',10:'day'})
assert d.precision.notna().all()
d['year'] = pd.to_datetime(date, format='mixed', errors='raise').dt.year
```

## 5. Unknown tempo

The four-second recording has no usable BPM estimate. A zero would drag down the average tempo. Keep this recording with a null tempo.

1 tempo set to null

```python
zero = d.tempo.eq(0)
d.loc[zero,'tempo'] = float('nan')
```

## 6. Very short recordings

Milliseconds are easy to misread. Convert to seconds and flag recordings below 30 seconds. Keep them in the main sample and test the cutoff separately.

2 short recordings

```python
d['seconds'] = d.duration_ms.div(1000)
d['short_clip'] = d.seconds.lt(30)
```

## 7. Zero popularity

Zero is within the score range. Removing these observations could favor popular tracks. Flag them and repeat the analysis without them.

2,703 zero-score rows kept

```python
assert d.track_popularity.between(0,100).all()
assert d.danceability.between(0,1).all()
d['zero_score'] = d.track_popularity.eq(0)
```

## 8. Repeated playlist membership

A playlist can carry several labels. Counting every row inflates membership. Keep one link per track and playlist, with every distinct label in a separate table.

582 extra links avoided

```python
keys = ['track_id','playlist_id']
tags = d[keys + ['playlist_genre','playlist_subgenre']].drop_duplicates()
links = d[keys].drop_duplicates()
```

## 9. Overlapping genres

Playlist genre describes context. Selecting the first label would hide crossovers. Count distinct genres and retain all labels for filtering.

1,687 tracks in multiple genres

```python
genres = tags.groupby('track_id').playlist_genre.nunique()
lists = links.groupby('track_id').size()
```

## 10. One vote per track

Frequent playlist appearances would overweight a track. Check that all track-level values agree first. Stop on conflicts and keep distinct IDs even for matching titles.

4,477 extra observations excluded

```python
audio = d.drop(columns=d.filter(regex='^playlist_').columns)
checks = audio.groupby('track_id').nunique(dropna=False)
assert checks.le(1).all().all()
tracks = audio.drop_duplicates('track_id').copy()
tracks['playlists'] = tracks.track_id.map(lists)
tracks['genres'] = tracks.track_id.map(genres)
```

SQLite and Parquet contain 28,356 tracks. SQLite retains 32,251 memberships and 32,833 label associations.

import base64, io, json, sqlite3, html
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
db = sqlite3.connect(root/'music.db')
data = pd.read_sql('SELECT track_id,danceability,track_popularity,seconds FROM tracks',db)
tags = pd.read_sql('SELECT DISTINCT track_id,playlist_genre FROM tags',db)
assert len(data)==data.track_id.nunique()
def plot(d):
    x,y = d.danceability,d.track_popularity
    groups = pd.qcut(x, 5)
    stats = y.groupby(groups, observed=True).agg(['mean', 'size', 'median'])
    r = x.corr(y)
    fig,axes = plt.subplots(1,2,figsize=(12,4),layout='constrained')
    left,right = axes
    grid=left.hexbin(x,y,gridsize=34,mincnt=1,bins='log',cmap='BuGn')
    fig.colorbar(grid,ax=left,label='Tracks (log scale)')
    left.set(xlabel='Danceability',ylabel='Popularity score',xlim=(0,1))
    bars=right.bar(['Low','2','3','4','High'],stats['mean'],color=['#186353']*4+['#34c489'])
    right.bar_label(bars,fmt='%.2f',padding=4)
    right.set(ylim=(0,65),xlabel='Danceability group',ylabel='Mean popularity')
    for ax in axes:
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,pad=6)
    buf=io.BytesIO()
    fig.savefig(buf,format='png',dpi=135)
    plt.close(fig)
    return dict(n=f'{len(d):,}',r=f'{r:.4f}',mean=f'{y.mean():.2f}',
        gap=f"{stats['mean'].iloc[-1]-stats['mean'].iloc[0]:+.2f}",
        zero=f'{x[y>0].corr(y[y>0]):.4f}',img=base64.b64encode(buf.getvalue()).decode())
views={'All tracks':plot(data)}
for genre, group in tags.groupby('playlist_genre'):
    views[genre.upper()]=plot(data[data.track_id.isin(group.track_id)])
audit=json.loads((root/'audit.json').read_text())
raw=pd.read_csv(root/'raw.csv',keep_default_na=False)
examples=raw.loc[raw.track_name.eq('NA')|raw.tempo.eq(0)|raw.track_album_release_date.str.len().lt(10),['track_name','track_artist','track_album_release_date','tempo','duration_ms']]
table=pd.concat([examples[examples.track_name.eq('NA')].head(1),examples[examples.tempo.eq(0)],examples.head(2)]).to_html(index=False)
steps=''
for i,s in enumerate(audit,1):
    steps+=f"""<article><small>Cleaning {i:02} / 10</small><h2>{s['title']}</h2>
    <strong>{s['count']:,} {s['unit']}</strong><p>{s['reason']}</p>
    <pre>{html.escape(s['code'])}</pre></article>"""
preview=pd.read_sql('SELECT track_name,year,precision,tempo,seconds,playlists,genres FROM tracks ORDER BY playlists DESC, track_id LIMIT 4',db).to_html(index=False)
db.close()
sample=pd.read_csv(root/'subset.csv')
assert sample.track_id.is_unique and set(sample.track_id)==set(data.loc[data.seconds.ge(30),'track_id'])
page=(root/'template.html').read_text().replace('@views',json.dumps(views)).replace('@steps',steps).replace('@table',table).replace('@preview',preview)
# Use exact source lines in the presentation, including their file line numbers.
import re
def excerpt(filename, prefixes):
    lines = (root/filename).read_text().splitlines()
    result = []
    for prefix in prefixes:
        number, code = next((i, line.strip()) for i,line in enumerate(lines,1)
                            if line.strip().startswith(prefix))
        code = re.sub(r"([a-zA-Z_]+)(?=\()", r"<em>\1</em>", html.escape(code,quote=False))
        result.append(f'<span tabindex="0"><i>{number}</i>{code}</span>')
    return '<pre class="source">' + ''.join(result) + '</pre>'

examples_code = [
    ('clean.py',['d = pd.read_csv','names =','missing =','d.loc[missing']),
    ('clean.py',['date =',"d['precision']","d['year']",'zero =','d.loc[zero',"d['zero_score']"]),
    ('clean.py',['keys =','links =','audio =','checks =','assert checks','tracks = audio']),
    ('dashboard.py',['x,y =','groups =','r = x.corr','grid=left.hexbin'])]
for index, (filename, prefixes) in enumerate(examples_code,1):
    page = page.replace(f'@code{index}', excerpt(filename,prefixes))
(root/'index.html').write_text(page)
(root/'Present.html').write_text(page.replace('update();mode(0);','update();mode(2);'))
print('Dashboard ready:',len(views),'views')

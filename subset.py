from pathlib import Path
import pandas as pd
root = Path(__file__).resolve().parent
sample = pd.read_parquet(root/'tracks.parquet', engine='pyarrow',
    columns=['track_id','danceability','track_popularity'],
    filters=[('seconds','>=',30)])
sample.to_csv(root/'subset.csv', index=False)
print(sample.shape, sample.danceability.corr(sample.track_popularity))

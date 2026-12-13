import click
import pandas as pd
import os
from urllib.request import urlretrieve
import pyarrow.parquet as pq
from sqlalchemy import create_engine
from tqdm.auto import tqdm

PREFIX = "https://d37ci6vzurychx.cloudfront.net/trip-data"

@click.command()
@click.option("--pg-user",default="root")
@click.option("--pg-pass",default="root")
@click.option("--pg-host",default="localhost", envvar="PG_HOST")
@click.option("--pg-port",default=5432, type=int)
@click.option("--pg-db",default="ny_taxi")
@click.option("--year",type=int,required=True)
@click.option("--month",type=int,required=True)
@click.option("--target-table",default=None)
@click.option("--chunksize",default=100_000,type=int)
@click.option("--taxi-type", required=True, type=click.Choice(['yellow','green']))
def run(pg_user,pg_pass,pg_host,pg_port,pg_db,year,month,target_table,chunksize,taxi_type):
    """Load one month of NYC yellow or green taxi data"""

    if target_table == None:
        target_table = f"{taxi_type}_tripdata_{year}_{month:02d}"
        
    url = f"{PREFIX}/{taxi_type}_tripdata_{year}-{month:02d}.parquet"

    engine = create_engine(f"postgresql://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_db}")

    filename = "temp_trip_data"

    urlretrieve(url,filename)
    
    pf = pq.ParquetFile(filename)
    total_batches = -(-pf.metadata.num_rows // chunksize)

    first = True
    for chunk in tqdm(pf.iter_batches(batch_size=chunksize),total=total_batches):
        df = chunk.to_pandas()
        
        if first:
            df.head(0).to_sql(name=target_table,con=engine,if_exists="replace",index=False)
            first=False
        df.to_sql(name=target_table,con=engine,if_exists="append",index=False)

    if os.path.exists('temp_trip_data'):
        os.remove('temp_trip_data')


if __name__ == "__main__":
    run()
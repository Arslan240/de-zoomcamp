import click
import pandas as pd
from sqlalchemy import create_engine
from tqdm.auto import tqdm


PREFIX = "https://github.com/DataTalksClub/nyc-tlc-data/releases/download/yellow"
DTYPE = {
    "VendorID": "Int64",            # capital I = integer that allows missing values
    "passenger_count": "Int64",
    "trip_distance": "float64",
    "RatecodeID": "Int64",
    "store_and_fwd_flag": "string",
    "PULocationID": "Int64",
    "DOLocationID": "Int64",
    "payment_type": "Int64",
    "fare_amount": "float64",
    "extra": "float64",
    "mta_tax": "float64",
    "tip_amount": "float64",
    "tolls_amount": "float64",
    "improvement_surcharge": "float64",
    "total_amount": "float64",
    "congestion_surcharge": "float64",
}
PARSE_DATES = ['tpep_pickup_datetime','tpep_dropoff_datetime']

@click.command()
@click.option("--pg-user",default="root")
@click.option("--pg-pass",default="root")
@click.option("--pg-host",default="localhost", envvar="PG_HOST")
@click.option("--pg-port",default=5432, type=int)
@click.option("--pg-db",default="ny_taxi")
@click.option("--year",default=2021,type=int)
@click.option("--month",default=1, type=int)
@click.option("--target-table",default="yellow_taxi_data")
@click.option("--chunksize",default=100_000,type=int)
def run(pg_user,pg_pass,pg_host,pg_port,pg_db,year,month,target_table,chunksize):
    """Load one month of NYC Yellow Taxi data into Postgres."""
    url = f"{PREFIX}/yellow_tripdata_{year}-{month:02d}.csv.gz" #02d turns 1 into 01
    engine = create_engine(f"postgresql://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_db}")

    df_iter = pd.read_csv(url, dtype=DTYPE, parse_dates=PARSE_DATES, iterator=True, chunksize=100_000)

    first = True
    for chunk in tqdm(df_iter):
        if first:
            chunk.head(0).to_sql(name=target_table, if_exists='replace', con=engine)
            first=False
        chunk.to_sql(name=target_table, con=engine, if_exists='append')


if __name__ == "__main__":
    run()
import requests
import pandas as pd
from sqlalchemy import create_engine,text
from datetime import timedelta
import click

PREFIX = "https://api.carbonintensity.org.uk/intensity"
DATE_FORMAT = "%Y-%m-%dT%H:%MZ"

def to_dataframe(data):
    df = pd.json_normalize(data)

    df['from'] = pd.to_datetime(df['from'],utc=True)
    df['to'] = pd.to_datetime(df['to'],utc=True)

    # rename columns
    df = df.rename(columns={'from':'period_start','to':'period_end','intensity.forecast': 'forecast','intensity.actual':'actual','intensity.index': 'intensity_index'})

    # change int64 to Int64 to accomodate null values in actual,forecast
    df = df.astype({'forecast':'Int64','actual':'Int64'})
    return df

def split_windows(start_date:pd.Timestamp,end_date: pd.Timestamp | None = None):
    window_pairs = []
    if end_date is None:
        window_pairs.append((start_date,start_date+timedelta(days=1)))
        return window_pairs

    if start_date >= end_date:
        raise ValueError(f"end date {end_date} must be after start date {start_date}")

    window_size = timedelta(days=14)

    current_start = start_date
    while current_start < end_date:
        window_end = min(current_start + window_size, end_date)
        window_pairs.append((current_start,window_end))
        current_start = window_end

    return window_pairs    

def fetch_window(start_date:pd.Timestamp,end_date: pd.Timestamp):
    start = start_date.strftime(DATE_FORMAT)
    end = end_date.strftime(DATE_FORMAT)

    url = f"{PREFIX}/{start}/{end}"
    response = requests.get(url, timeout=30)

    # check for any 500,40X errors which won't crash the program automatically
    response.raise_for_status()

    body = response.json()
    data = body['data']
    return data

def run(start, end=None):
    """Plain function: does the work, returns a DataFrame. No Click."""
    start = pd.to_datetime(start, utc=True)
    if end is not None:
        end = pd.to_datetime(end, utc=True)

    window_pairs = split_windows(start, end)

    data = []
    for window_start, window_end in window_pairs:
        data += fetch_window(window_start, window_end)

    df = to_dataframe(data)
    df = df.drop_duplicates(subset=['period_start'], ignore_index=True)
    return df

def load(df, engine):
    """We upsert the rows in this func. Update any similar rows and add new rows to the table carbon_intensity"""
    min_period_start = df['period_start'].min()
    max_period_start = df['period_start'].max()

    with engine.begin() as conn:
        # create the table first
        conn.execute(text("CREATE TABLE IF NOT EXISTS carbon_intensity "
        "(period_start TIMESTAMPTZ PRIMARY KEY, period_end TIMESTAMPTZ NOT NULL, forecast INTEGER, actual INTEGER, intensity_index VARCHAR)"))

        # delete the rows from the table which has our min and max period starts
        conn.execute(text("DELETE FROM carbon_intensity WHERE period_start >= :min AND period_start <= :max"),{"min":min_period_start,"max":max_period_start})

        df.to_sql(con=conn,name="carbon_intensity",if_exists="append",index=False)


@click.command()
@click.option('--start', required=True, help="UTC, ISO 8601: YYYY-MM-DD or YYYY-MM-DDTHH:MM")
@click.option('--end', help="UTC, ISO 8601, exclusive. Omit to fetch one day from --start.")
@click.option('--pg-user',required=True,envvar="PG_USER",help="User for postgresql.")
@click.option('--pg-pass',required=True,envvar="PG_PASS",help="Password for postgresql")
@click.option('--pg-host',default="localhost",envvar="PG_HOST")
@click.option('--pg-port',default=5432,envvar="PG_PORT",type=int)
@click.option('--pg-db',default="gridwatch",envvar="PG_DB",)
def main(start, end,pg_user,pg_pass,pg_host,pg_port,pg_db):
    """Terminal entry point: reads options, calls run(), shows the result."""
    url = f"postgresql://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_db}"
    
    df = run(start, end)
    engine = create_engine(url)
    load(df,engine)
    print(f"{len(df)} rows")
    print(df.head())


if __name__ == "__main__":
    main()
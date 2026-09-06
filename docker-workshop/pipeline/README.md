`docker run -it --rm \
  -e POSTGRES_USER="root" \
  -e POSTGRES_PASSWORD="root" \
  -e POSTGRES_DB="ny_taxi" \
  -v ny_taxi_postgres_data:/var/lib/postgresql \
  -p 5432:5432 \
  --network=pg-network \
  --name=pgdatabase \
  postgres:18`

- `-e` sets environment variables
- `-v` sets volume in our host machine, the data is persisted. `-v host_folder_name:path_in_container`
- `-p host_port:container_port` this is for port mapping, we forward 5432 port in our machine to port 5432 in the container, so any request to 5432 is forwarded to container


`uv run pgcli -h localhost -p 5432 -u root -d ny_taxi`
- `-h` is host name
- `-p` is port
- `-u` is username
- `-d` is db name
- password will be asked when run this command



<!-- this runs the container on the network pg-network so it can discover postgressql running on the same network as well. -->
docker run -it \
  --network=pg-network \
  taxi_ingest:v001 \
    --pg-user=root \
    --pg-pass=root \
    --pg-host=pgdatabase \
    --pg-port=5432 \
    --pg-db=ny_taxi \
    --target-table=yellow_taxi_data_2021_2 \
    --year=2021 \
    --month=2 \
    --chunksize=100000


<!-- This runs the postgres using a ui instead of cli. it runs on the same network and name -->
 docker run -it \
  -e PGADMIN_DEFAULT_EMAIL="admin@admin.com" \
  -e PGADMIN_DEFAULT_PASSWORD="root" \
  -v pgadmin_data:/var/lib/pgadmin \
  -p 8085:80 \
  --network=pg-network \
  --name pgadmin \
  dpage/pgadmin4
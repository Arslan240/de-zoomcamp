`docker run -it --rm \
  -e POSTGRES_USER="root" \
  -e POSTGRES_PASSWORD="root" \
  -e POSTGRES_DB="ny_taxi" \
  -v ny_taxi_postgres_data:/var/lib/postgresql \
  -p 5432:5432 \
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
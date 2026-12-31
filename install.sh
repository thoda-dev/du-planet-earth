#!/bin/sh
# Install Earth on the MyDU server of this machine.
#   ./install.sh /path/to/mydu [options]
# The options are those of install.py, for example --position "X Y Z".

if [ $# -lt 1 ] || [ ! -f "$1/docker-compose.yml" ]; then
    echo "Usage: ./install.sh /path/to/mydu [options]"
    echo "/path/to/mydu is the MyDU folder, the one that contains docker-compose.yml."
    exit 1
fi
here=$(cd "$(dirname "$0")" && pwd)
cd "$1" || exit 1
shift

if docker compose version >/dev/null 2>&1; then
    compose() { docker compose "$@"; }
elif docker-compose version >/dev/null 2>&1; then
    compose() { docker-compose "$@"; }
else
    echo "Docker Compose was not found."
    exit 1
fi
if ! docker info >/dev/null 2>&1; then
    echo "Docker does not answer. Is it running? You may need sudo."
    exit 1
fi

# MyDU provides this container with Python for its own administration scripts.
earth() {
    compose run --rm -e PYTHONIOENCODING=utf-8:replace -v "$here:/earth" --entrypoint python3 sandbox /earth/install.py --docker "$@"
}

earth "$@"
code=$?
[ $code -eq 3 ] || exit $code

echo
printf "The server must restart now. Connected players will be disconnected. Press Enter to continue. "
read -r _
compose down || exit 1
compose up -d kafka postgres mongo rabbitmq redis zookeeper smtp || exit 1
echo "Waiting for the database..."
tries=0
until compose exec -T postgres pg_isready -U postgres >/dev/null 2>&1 || [ $tries -ge 60 ]; do
    tries=$((tries + 1))
    sleep 2
done
sleep 5
compose up -d front node voxel market orleans constructs backoffice queueing || exit 1
sleep 5
compose up -d nodemanager nginx prometheus logrotate || exit 1

if grep -q '"finished"' "$here/install_state.json"; then
    echo
    echo "Done. Everything is installed."
    exit 0
fi
echo
echo "Last part: the territories and the bot orders. Sign in once more."
earth "$@"

#!/bin/sh

set -e

. /opt/pysetup/.venv/bin/activate

#pip install newrelic

exec "$@"

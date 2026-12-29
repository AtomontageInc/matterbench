#!/bin/zsh
# Start the private review room. No model or Studio starts at launch.
set -eu
cd -- "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
umask 077
if [[ ! -x .venv/bin/python ]]; then
    print -u2 "MatterFactory needs the MatterBench Python environment. Run uv sync --frozen --python 3.12 in this checkout."
    exit 1
fi
exec .venv/bin/python -BEs -m matterfactory serve --open --port 7846

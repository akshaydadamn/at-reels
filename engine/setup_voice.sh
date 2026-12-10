#!/bin/sh
# Sets up the owner's cloned voice. Needs the private repo akshaydadamn/at-voice cloned next to this repo
# (../at-voice/ref.wav). Usage: sh engine/setup_voice.sh  ->  then export the two vars it prints.
set -e
cd "$(dirname "$0")/.."
python3 -m venv .venv-cb
.venv-cb/bin/pip install -q --upgrade pip
.venv-cb/bin/pip install -q chatterbox-tts "setuptools<81"
.venv-cb/bin/python -c "import chatterbox.mtl_tts" 
echo "export REEL_CLONE_PY=$(pwd)/.venv-cb/bin/python"
echo "export REEL_VOICE_REF=$(cd ../at-voice && pwd)/ref.wav"

#!/bin/bash
cd /home/container || cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH}:.local/lib/python3.14/site-packages"
if [ -f requirements.txt ]; then
  pip install -U --prefix .local -r requirements.txt
fi
exec python bot.py

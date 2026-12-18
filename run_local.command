#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "Creating Python 3.13 virtual environment..."
  python3.13 -m venv .venv
fi
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-capstone2.txt
if [ ! -f .env.capstone2 ] && [ -f .env.capstone2.example ]; then
  cp .env.capstone2.example .env.capstone2
  echo "Created .env.capstone2. Add your OPENAI_API_KEY and run this script again."
  open -e .env.capstone2 2>/dev/null || true
  exit 0
fi
streamlit run app_capstone2.py

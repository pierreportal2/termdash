# termdash

simple terminal dashboard. shows weather, hn headlines, random quotes.

## install

```bash
cd termdash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## run

```bash
# one shot
python -m terminal_dashboard.main --once

# refresh every 2 min
python -m terminal_dashboard.main --panels weather,quote --refresh 120
```

## panels

- `weather` - current weather (uses wttr.in)
- `headlines` - top hn stories
- `quote` - random quote

uses rich for nice formatting, falls back to plain ascii if not installed.

## notes

panels cache their data so if an api fails it shows stale data with a timestamp.

mostly made this to learn rich/textual.

# Autopilot Portfolio

A public, read-only showcase of a rules-based trading bot run with **practice money** (paper trading,
real market prices): an ETF basket that follows the market mood, a monthly options strategy, crypto and a
stock-ideas portfolio, each compared with simply buying and holding.

- The site only reads the percentage-only snapshot in `data/`. It has no broker connection, no keys and
  no controls.
- The snapshot is produced on the owner's machine by a private export script and pushed here after the
  bot's evening checks.
- Not investment advice.

Run locally: `pip install -r requirements.txt` then `streamlit run app/Home.py`.

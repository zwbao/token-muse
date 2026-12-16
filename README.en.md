# Token Muse

[简体中文](README.md) · [Download](https://github.com/zwbao/token-muse/releases/latest) · [MIT](LICENSE)

**Which model wore the crown this year?** Turn local AI agent usage logs into a single illustrated annual recap. Token Muse works as a standalone command or an agent skill. The poster, titles and captions are in Simplified Chinese.

![Token Muse poster made with the built-in synthetic sample](references/example.png)

The top three models determine the characters. The calendar shows daily volume, with separate marks for activity without token counts and for days with no records. The poster also includes streaks, monthly totals, cache reuse and an API list-price estimate.

## Try it locally

Use Python 3.10 or newer. On macOS or Linux, download and unpack `token-muse-skill.zip` from [Releases](https://github.com/zwbao/token-muse/releases/latest), or clone the repository. From the project root, run the following commands.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./scripts/run --demo --handle haru -o out/demo.png
```

The demo uses a fixed synthetic data set and never scans your home directory. The first installation may require access to a Python package index. You can also prepare wheels in advance and install them using `--no-index --find-links ./wheels`. Runtime needs no network connection, website account or API key.

On Windows, use `py -3 -m venv .venv`, install the same requirements with `.venv\Scripts\python.exe -m pip install -r requirements.txt`, then use `.venv\Scripts\python.exe -B scripts\token_muse.py` in place of `./scripts/run`.

## Make your own poster

```sh
# List the local clients and their identifiers
./scripts/run --list-sources

# Current year, selected clients, optional reusable snapshot and price breakdown
./scripts/run --sources claude,codex --handle sky \
  --out out/recap.png --export out/usage.json --audit out/prices.csv

# Render again from the snapshot, with one seat per model family
./scripts/run --input out/usage.json --squad family \
  --out out/families.png --caption out/caption.txt

# Add logs recorded after the previous cutoff in the same calendar year
./scripts/run --baseline out/usage.json --sources claude,codex \
  --out out/updated.png --export out/updated.json
```

Omit `--sources` to scan all supported clients. Omit `--handle` to keep the poster anonymous. Use `--year` and `--tz` for an explicit calendar year and time zone. The default output is a 3200 × 2000 PNG. Existing files are protected unless you specify `--force`.

## Install as a skill

Place the extracted `token-muse` folder in `~/.codex/skills/` or another compatible skills directory. Install the dependencies at the final location. Reload your skills, then try the following request.

> Use $token-muse to make my annual token recap from local Codex and Claude Code logs. Keep my name off the poster.

## Privacy and accuracy

- The renderer uses the bundled fonts, illustrations and price table. The local scripts do not upload data, invoke remote image generation, or install packages automatically. Use a local terminal for a fully offline workflow. A hosted assistant can receive any text or output shared with it.
- The 19 adapters cover known client formats and locations. Coverage depends on the platform, client version and log retention. Empty results are reported explicitly. Usage is never filled in with sample data.
- API estimates use the bundled USD price snapshot. Missing rates are excluded, and the poster shows the share of tokens priced. Subscription fees, discounts and historical prices may differ. Active time counts five-minute intervals containing events and should not be interpreted as hours worked.
- Keep your own poster, JSON, CSV and captions private until you have reviewed them. For bug reports, use synthetic data. See the [methodology](references/method.md) and [artwork notes](references/assets.md) in Chinese.

## Development and credits

Run `.venv/bin/python -B -m unittest discover -s tests -v` to test with isolated fixtures.

Inspired by the activity wall in [token-wrapped](https://github.com/sleep9ull/token-wrapped). The project is distributed under the [MIT License](LICENSE). [Barlow](assets/fonts/barlow-OFL.txt) and [Noto Sans SC](assets/fonts/notosanssc-OFL.txt) retain their respective SIL Open Font Licenses.

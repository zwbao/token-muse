# Token Muse

[简体中文](README.md) · [Methodology in Chinese](references/method.md) · [MIT](LICENSE)

**Which model wore the crown this year?** Token Muse turns local usage logs from Claude Code, Codex, Gemini CLI and other agents into an illustrated annual recap in Simplified Chinese.

## Use Codex (recommended)

Open Codex on your computer and send this message.

```text
Install the skill at https://github.com/zwbao/token-muse and make my annual token poster.
```

The initial installation may need internet access to download the skill and its dependencies. Usage analysis, cost estimates and rendering run locally. The default output is a 3200 × 2000 PNG.

![Token Muse poster made with the built-in synthetic sample](references/example.png)

*This example uses synthetic data. Your own top models, usage patterns and milestones determine the characters, calendar and title.*

### Once installed, ask for variations

> Use `$token-muse` to make this year's poster with the handle sky. Only count Claude Code and Codex.
>
> Use `$token-muse` to rank the top three model families and write a caption for sharing the poster.

## Other ways to run Token Muse

<details>
<summary>Manual installation, offline setup and Windows</summary>

Use Python 3.10 or newer. Download and unpack `token-muse-skill.zip` from [Releases](https://github.com/zwbao/token-muse/releases/latest), or clone the repository. From the project root on macOS or Linux, run the following commands.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
sh scripts/run --demo --handle haru -o out/demo.png
```

The demo uses a fixed synthetic data set and never scans your home directory. The first installation may require access to a Python package index. You can also prepare wheels in advance and install them using `--no-index --find-links ./wheels`. Runtime needs no network connection, website account or API key.

On Windows, use `py -3 -m venv .venv`, install the same requirements with `.venv\Scripts\python.exe -m pip install -r requirements.txt`, then use `.venv\Scripts\python.exe -B scripts\token_muse.py` in place of `sh scripts/run`.

The skill lives at the repository root. The arguments for Codex's skill installer are `--repo zwbao/token-muse --path . --name token-muse`. For a manual install, place the extracted `token-muse` directory in `~/.codex/skills/` or another compatible skills directory, then install the dependencies there. If the skill does not appear, restart Codex. See the [Codex skills guide](https://developers.openai.com/codex/skills/#install-curated-skills-for-local-use).

</details>

<details>
<summary>Command-line examples and options</summary>

```sh
# List the local clients and their identifiers
sh scripts/run --list-sources

# Current year, selected clients, optional reusable snapshot and price breakdown
sh scripts/run --sources claude,codex --handle sky \
  --out out/recap.png --export out/usage.json --audit out/prices.csv

# Render again from the snapshot, with one seat per model family
sh scripts/run --input out/usage.json --squad family \
  --out out/families.png --caption out/caption.txt

# Add logs recorded after the previous cutoff in the same calendar year
sh scripts/run --baseline out/usage.json --sources claude,codex \
  --out out/updated.png --export out/updated.json
```

Omit `--sources` to scan all supported clients. Omit `--handle` to keep the poster anonymous. Use `--year` and `--tz` for an explicit calendar year and time zone. Existing files are protected unless you specify `--force`.

</details>

## Privacy and accuracy

- The renderer uses the bundled fonts, illustrations and price table. The local scripts do not upload data, invoke remote image generation, or install packages automatically. Use a local terminal for a fully offline workflow. A hosted assistant can receive any text or output shared with it.
- The 19 adapters cover known client formats and locations. Coverage depends on the platform, client version and log retention. Empty results are reported explicitly. Usage is never filled in with sample data.
- API estimates use the bundled USD price snapshot. Missing rates are excluded, and the poster shows the share of tokens priced. Subscription fees, discounts and historical prices may differ. Active time counts five-minute intervals containing events and should not be interpreted as hours worked.
- Keep your own poster, JSON, CSV and captions private until you have reviewed them. For bug reports, use synthetic data. See the [methodology](references/method.md) and [artwork notes](references/assets.md) in Chinese.

## Development and credits

<details>
<summary>Run the local tests</summary>

Run `.venv/bin/python -B -m unittest discover -s tests -v` to test with isolated fixtures.

</details>

Inspired by the activity wall in [token-wrapped](https://github.com/sleep9ull/token-wrapped). The project is distributed under the [MIT License](LICENSE). [Barlow](assets/fonts/barlow-OFL.txt) and [Noto Sans SC](assets/fonts/notosanssc-OFL.txt) retain their respective SIL Open Font Licenses.

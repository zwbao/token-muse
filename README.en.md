# Token Muse

[简体中文](README.md) · [Characters](references/characters.png) · [Methodology in Chinese](references/method.md) · [MIT](LICENSE)

**Which model wore the crown this year?** Token Muse turns local usage logs from Claude Code, Codex, Gemini CLI and other agents into an illustrated annual recap in Simplified Chinese.

## Use Codex (recommended)

Open Codex on your computer and send this message.

```text
Install the skill at https://github.com/zwbao/token-muse and make my annual token poster.
```

The initial installation may need internet access to download the skill and its dependencies. Usage analysis, cost estimates and rendering run locally. The default output is a 3200 × 2000 PNG.

**Scanned a friend's poster?** Send the line above to Codex on your computer. The QR code opens this README. It carries no personal data and does not run an installer.

![Token Muse poster made with the built-in synthetic sample](references/example.png)

*This example uses synthetic data. Your own top models, usage patterns and milestones determine the characters, calendar and title.*

### Once installed, ask for variations

> Use `$token-muse` to make this year's poster with the handle sky. Only count Claude Code and Codex.
>
> Use `$token-muse` to rank the top three model families and write a caption for sharing the poster.

## What's on the poster

- The top model gets the crown. Two more join the lineup when available. [64 families](references/characters.png) have their own artwork. You can also group different versions into one family.
- **18 volume tiers** range from a first token to 10¹⁸ tokens. **15 activity styles** describe habits such as a weekend preference or a favorite model. [See the rules in Chinese](references/guide.md).
- The calendar, monthly bars, peak day, streaks, cache usage and USD estimate come from local records. The poster shows how many tokens could be priced.
- The default QR code links to this repository. Ask Codex to hide it or use `--no-qr`. Generate a character sheet without any usage data using `--gallery`.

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

The skill lives at the repository root. Use `--repo zwbao/token-muse --path . --name token-muse --method download` with the Codex skill installer. For a manual install, place the extracted `token-muse` directory in `~/.codex/skills/` or another compatible skills directory, then install the dependencies there. If the skill does not appear, restart Codex. See the [Codex skills guide](https://developers.openai.com/codex/skills/#install-curated-skills-for-local-use).

**Interrupted download.** The archive includes fonts and all the character art. If the download times out or reports `IncompleteRead`, ask Codex to switch to Git. The installer accepts `--method git` in place of `--method download`. A shallow clone into an empty directory also works.

```sh
git clone --depth 1 https://github.com/zwbao/token-muse.git ~/.codex/skills/token-muse
```

**Missing scripts after installation.** Run `python3 -I -B check_install.py` in the installed folder (on Windows, `py -3 -I -B check_install.py`). The check uses only the standard library and needs no network or usage logs. Some installers check out only the files at the repository root. For a fresh, clean sparse checkout of this repository, run `git sparse-checkout disable` inside the installed directory to retrieve the missing files, then run the check again. This may need internet access. For offline setup, use the complete release archive.

</details>

<details>
<summary>Command-line examples and options</summary>

```sh
# List the local clients and their identifiers
sh scripts/run --list-sources

# Inspect the bundled rate card without reading any personal logs
sh scripts/run --coverage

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
- API estimates use the bundled USD price snapshot, including some historical and third-party reference rates. Missing rates are excluded. Use `--audit` for per-model costs, sources and reasons for missing prices. Subscription fees, discounts and historical prices may differ. Active time counts five-minute intervals containing events and should not be interpreted as hours worked.
- Keep your own poster, JSON, CSV and captions private until you have reviewed them. For bug reports, use synthetic data. See the [methodology](references/method.md) and [artwork notes](references/assets.md) in Chinese.

## Development and credits

<details>
<summary>Run the local tests</summary>

Run `.venv/bin/python -B -m unittest discover -s tests -v` to test with isolated fixtures.

</details>

Inspired by the activity wall in [token-wrapped](https://github.com/sleep9ull/token-wrapped). The project is distributed under the [MIT License](LICENSE). [Barlow](assets/fonts/barlow-OFL.txt) and [Noto Sans SC](assets/fonts/notosanssc-OFL.txt) retain their respective SIL Open Font Licenses.

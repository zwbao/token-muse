![Token Muse — Doubao, Claude, GPT, Gemini and DeepSeek](references/banner.png)

<p align="center"><a href="README.md">中文</a> · <a href="references/characters.png">Cast</a> · <a href="references/guide.md">Scoring</a> · <a href="https://github.com/zwbao/token-muse/releases/latest">Download</a></p>

# Who ate your tokens?

**Token Muse** turns your three most-used models into a team portrait. First place gets the crown. If Claude sweeps the podium, you get three Claudes.

Paste this into **Codex** on your computer to get **one landscape recap and four portrait cards** in Simplified Chinese.

```text
Install the skill at https://github.com/zwbao/token-muse and make my annual token poster.
```

Supports [19 tools](references/method.md) including Codex, Claude Code and Gemini CLI. Installation may need internet access. After that, analysis, pricing and rendering run locally without log uploads or API keys.

## Your year in one image

![Synthetic example with GPT-5.4 in first place, 300 active days and a 39-day streak](references/example.png)

In the built-in demo, **@haru** used GPT-5.4 for **38%** of all tokens. Claude and Gemini took second and third. The calendar shows **300 active days** and a **39-day streak**.

## Four cards for your feed

The same run produces a **3200 × 2000** overview and **four 1440 × 1920** portraits sized for Xiaohongshu (RedNote). Tap a preview to inspect the demo data.

<p align="center">
  <a href="references/cards/cover.png"><img src="references/cards/cover.png" alt="01 Token total, personal titles and top three models" width="48%"></a>
  <a href="references/cards/lineup.png"><img src="references/cards/lineup.png" alt="02 Model rankings and favorite tools" width="48%"></a>
  <br>
  <a href="references/cards/calendar.png"><img src="references/cards/calendar.png" alt="03 Daily heatmaps, monthly totals and peak day" width="48%"></a>
  <a href="references/cards/cost.png"><img src="references/cards/cost.png" alt="04 API estimate, pricing coverage and token breakdown" width="48%"></a>
</p>

The overview and final card carry the same QR code for everyone. It opens this README and contains no personal data. Ask Codex to hide it or pass `--no-qr`.

## What makes it yours?

- **Your lineup.** [64 model families and 91 poses](references/characters.png). Rank individual models or give each family one seat. A single model gets a solo portrait.
- **Your titles.** [18 usage milestones and 15 activity styles](references/guide.md). Reach a trillion tokens and you can still earn the title for taking weekends off.
- **Your busiest day.** An orange star marks your peak. The calendar distinguishes measured usage, signs of activity without token counts, and days with no records.
- **Your API estimate.** Input, cache reads, cache writes and output are priced separately. Unpriced tokens still count toward usage. Check the coverage percentage alongside the dollar estimate and refer to your provider for actual charges.

## Try asking Codex

> Use `$token-muse` to count only Codex and Claude Code, sign the images as sky and write a caption.

> Use `$token-muse` to rank model families, hide the QR code and export a cost breakdown by model.

> Use `$token-muse` to combine this snapshot from my other computer with my local logs and make this year's recap.

<details>
<summary><b>Using two computers?</b> Transfer one private snapshot between devices</summary>

On computer A, ask Codex to export your annual Token Muse snapshot as `snapshot-A.json`. Transfer the file privately. On B, use the third prompt above with its local path. An older merge-kit ZIP works too.

Use independent logs from the same calendar year with matching timezone offsets. Synced sessions may be counted twice because snapshots omit session IDs. The tool combines amounts and takes the union of active dates and five-minute intervals. Older snapshots with only a duration total produce a merged recap without active hours. Snapshots may reveal when you were active. Keep them private.

</details>

## Other ways to run Token Muse

<details>
<summary>Manual installation, offline setup and Windows</summary>

Use Python 3.10 or newer. Download and unpack `token-muse-skill.zip` from [Releases](https://github.com/zwbao/token-muse/releases/latest), or clone the repository. From the project root on macOS or Linux, run the following commands.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
sh scripts/run --demo --handle haru -o out/demo.png
```

The demo uses a fixed synthetic data set and never scans your home directory. Look for `out/demo.png` and the four numbered files in `out/demo-小红书/`. The first installation may require access to a Python package index. You can also prepare wheels in advance and install them using `--no-index --find-links ./wheels`.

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

# Combine local usage up to A's cutoff with a private snapshot from A
sh scripts/run --merge snapshot-A.json -o out/together.png

# Combine two snapshots without scanning the home directory
sh scripts/run --input snapshot-B.json --merge token-muse-merge-kit.zip \
  --out out/joint.png --export out/joint.json
```

Omit `--sources` to scan all supported clients. Omit `--handle` to keep the poster anonymous. Use `--year` and `--tz` for an explicit calendar year and time zone. Existing files are protected unless you specify `--force`.

Repeat `--merge` for additional independent snapshots. A ZIP must contain exactly one `snapshot.json` or `snapshot-*.json`. The tool reads that file in place. It never runs bundled scripts. Use `--input` for snapshot-only processing. A merged report preserves each source's available data and warns if cutoffs differ. `--export` can include five-minute interval IDs and hashes of the merged counters, so keep the snapshot private.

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

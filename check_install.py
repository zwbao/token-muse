"""Check a fresh installation using only Python's standard library.

Keep this file at the repository root. A sparse checkout can leave SKILL.md
in place without any subdirectories. Never read usage logs or fetch files here.
"""

import sys
from pathlib import Path

MODULES = (
    "__init__ archives cards collect databases errors honors merge poster pricing reader "
    "report repo_qr rollouts streams"
)
REQUIRED = (
    "SKILL.md",
    "agents/openai.yaml",
    "requirements.txt",
    "scripts/run",
    "scripts/token_muse.py",
    *(f"scripts/muse/{name}.py" for name in MODULES.split()),
    "assets/icon.svg",
    "assets/prices-usd.json",
    "assets/fonts/NotoSansSC.ttf",
    *(
        f"assets/fonts/Barlow-{face}.ttf"
        for face in ("BlackItalic", "Bold", "ExtraBoldItalic", "SemiBold")
    ),
    *(f"assets/team-{key}.png" for key in "abcdefghijklmnopqrstuvwx"),
)


def usable(path):
    try:
        if not path.is_file() or path.stat().st_size == 0:
            return False
        if path.suffix == ".png":
            # Detect truncated downloads before reading a user's annual log.
            with path.open("rb") as fp:
                if fp.read(8) != b"\x89PNG\r\n\x1a\n":
                    return False
                fp.seek(-12, 2)
                return fp.read(12) == b"\x00\x00\x00\x00IEND\xaeB\x60\x82"
        return True
    except OSError:
        return False


def main(root):
    missing = [name for name in REQUIRED if not usable(root / name)]
    if not missing:
        print("Token Muse 运行文件齐全。")
        return 0
    print(
        f"Token Muse 安装不完整，{len(missing)} 项缺失或损坏。"
        + "、".join(missing[:4])
        + "。请检查 Git 稀疏检出，或重新解压完整的发布包。",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(Path(__file__).resolve().parent))

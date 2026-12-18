"""Local first messages for chat, Agent Skills and MCP clients."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGS = "ru uk be kk ky uz tg tk az hy ka ro en".split()


def welcome(lang="ru"):
    key = lang.lower().replace("_", "-").split("-")[0]
    key = {"kz": "kk", "ua": "uk", "by": "be", "kg": "ky", "md": "ro", "mo": "ro"}.get(key, key)
    if key not in LANGS:
        raise ValueError(" / ".join(LANGS))
    return (ROOT / "languages" / (key + ".md")).read_text(encoding="utf8").strip()


def captions(code):
    keys = "chronicle private family evidence documents next tree start hidden dispute theory one many against again unread original restored".split()
    for line in (ROOT / "languages/print.tsv").read_text(encoding="utf8").splitlines():
        lang, *titles = line.split("\t")
        if lang == code:
            return dict(zip(keys, titles, strict=True))
    raise ValueError("Неизвестный язык издания")

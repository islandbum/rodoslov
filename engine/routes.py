"""Offline shortlist. The agent checks jurisdictions and current access separately."""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVENTS = {"birth": "рождение", "marriage": "брак", "death": "смерть",
          "household": "состав семьи", "military": "служба", "move": "переселение"}


def directory():
    with (ROOT / "guides/archives.tsv").open(encoding="utf8") as f:
        yield from csv.DictReader(f, delimiter="\t")


def normalize(value):
    return " ".join(re.findall(r"[\w]+", value.lower().replace("ё", "е")))


def records(event, year):
    if event == "military":
        return "карточка, донесение или наградной лист. Сверить год, место призыва и родственника"
    if event == "move":
        return "списки прибывших и выбывших, переселенческие дела по обоим местам"
    if event == "household":
        if year is None:
            return "подворные и посемейные списки, с уточнением периода"
        if year < 1860:
            return "ревизские сказки и исповедные ведомости, если они велись в этой местности"
        return "переписные листы, домовые или похозяйственные книги по периоду и типу поселения"
    sections = {"birth": "рождения и крещения", "marriage": "браки и венчания",
                "death": "смерти и погребения"}
    if year is None or 1917 <= year <= 1925:
        return f"уточнить переход от приходских к гражданским книгам · {sections[event]}"
    if year < 1917:
        return f"книга общины или прихода · {sections[event]}"
    return f"акт о событии «{EVENTS[event]}» · уточнить орган регистрации и передачу в архив"


def plan(place="", year=None, event="birth", basis=""):
    if event not in EVENTS or (year is not None and
                               (type(year) is not int or not 1000 <= year <= 2100)):
        raise ValueError("Проверьте тип события и год")
    area = f" {normalize(place)} "
    targets = []
    for row in directory():
        matches = [key for key in row["keys"].split("|") if f" {normalize(key)} " in area]
        if not matches:
            continue
        if row["scope"] == "war":
            if event != "military" or year is None or not int(row["from"]) <= year <= int(row["to"]):
                continue
        rank = {"war": 3, "local": 2, "national": 1}[row["scope"]]
        targets.append((rank, max(map(len, matches)), row))
    targets.sort(key=lambda x: x[:2], reverse=True)
    action = records(event, year)
    result = []
    for _, _, row in targets[:3]:
        result.append({"archive": row["title"], "url": row["url"],
                       "check": row["hint"] if row["scope"] == "war" else action + ". " + row["hint"],
                       "access": row["access"] + ". Условия и цену проверить на сайте"})
    questions = []
    if not place.strip() or not targets:
        questions.append("Уточнить страну и регион, ближайший город и старое название места")
    if year is None:
        questions.append("Уточнить хотя бы десятилетие")
    if len([t for t in targets if t[0] == 2]) > 1:
        questions.append("Разделить возможные места и проверить границы на дату события")
    return {"first": ("Проверить шифр из строки «Основание» · " + basis.strip()) if basis.strip()
            else "Сверить с домашними документами и установить территорию на дату события",
            "look_for": action, "candidates": result, "clarify": questions,
            "fallback": "Искать у хранителя по месту события и в соседней юрисдикции. "
                        "Проверить второй экземпляр и каталог https://www.familysearch.org/en/search/catalog/",
            "limit": "Предварительный подбор по топонимам. Наличие книги и доступ к кадрам не проверены."}

"""An editable case file with explicit reading coverage and source lineage."""
import json
import os
from pathlib import Path
from .routes import ROOT
from .reading import inspect_volume


def blank():
    return {"question": "", "next": "", "people": {}, "documents": {}, "links": [],
            "volumes": [], "journal": [], "photos": []}


def create(folder):
    folder = Path(folder).expanduser().resolve()
    if folder == ROOT or ROOT in folder.parents:
        raise ValueError("Выберите новое место вне папки Родослова")
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    (folder / "originals").mkdir(mode=0o700)
    path = folder / "case.json"
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w", encoding="utf8") as f:
        json.dump(blank(), f, ensure_ascii=False, indent=2)
    return path


def audit(data):
    issues, reviews, links, unfinished = [], [], [], []
    people, docs = data["people"], data["documents"]
    for key, doc in docs.items():
        if any(not doc.get(field, "").strip() for field in ("origin", "where", "excerpt")):
            issues.append(f"{key} · заполните происхождение, шифр и выписку")
    edges = {}
    for rel in data["links"]:
        a, b = rel["parent"], rel["child"]
        label = f"{a} → {b}"
        if a not in people or b not in people or a == b:
            issues.append(f"{label} · проверьте участников")
        if a in edges.setdefault(b, set()):
            issues.append(f"{label} · повтор связи")
        edges[b].add(a)
        support, against = rel["for"], rel["against"]
        if (set(support) | set(against)) - docs.keys():
            issues.append(f"{label} · ссылка на отсутствующий документ")
        roots = {docs[k]["origin"].strip().casefold() for k in support if k in docs and docs[k].get("origin")}
        if not rel.get("why", "").strip():
            issues.append(f"{label} · объясните, почему это та же семья")
        state = "спор" if against else ("несколько оснований" if len(roots) > 1 else
                                       "один источник" if roots else "версия")
        links.append({"edge": label, "state": state, "sources": len(roots)})
    for p in people:
        queue, seen = [p], set()
        while queue:
            node = queue.pop()
            if node in seen:
                continue
            seen.add(node)
            if p in edges.get(node, set()):
                issues.append(f"{p} · цикл в родословной")
                break
            queue.extend(edges.get(node, ()))
    volumes_seen = set()
    for v in data["volumes"]:
        if not isinstance(v, dict):
            issues.append("Некорректная карточка тома")
            continue
        if v.get("ref") in volumes_seen:
            issues.append("Повтор шифра. Обозначьте раздел и диапазон в ref")
        volumes_seen.add(v.get("ref"))
        errors, pending = inspect_volume(v)
        issues.extend(f"{v.get('ref', '?')} · {e}" for e in errors)
        if errors:
            continue
        reviews.extend(pending)
        for goal, result in v["results"].items():
            if result["outcome"] == "open":
                unfinished.append(f"{v['ref']} · {goal}")
    return {"issues": issues, "reread": reviews, "open": unfinished, "links": links,
            "priority": [v["basis"] for v in docs.values() if v.get("basis")]}


def handoff(data):
    result = audit(data)
    tasks = result["reread"]
    if not tasks:
        return "Нет задач на независимое чтение. Проверьте открытые вопросы в аудите."
    return ("Независимо прочитайте указанные кадры. Сверьте год и границы месяцев. "
            "Верните выписки с листами, неразборчивые места и фактический охват.\n\n"
            + json.dumps(tasks, ensure_ascii=False, indent=2))


def compare(before, after):
    """Highlight corrections, lost findings and downstream work using stable case IDs."""
    changes = []

    def event(kind, key, what):
        changes.append({"kind": kind, "item": key, "change": what})

    def diff(kind, old, new):
        for key in sorted(set(old) | set(new)):
            if key not in new:
                event(kind, key, "убрано")
            elif key not in old:
                event(kind, key, "добавлено")
            elif old[key] != new[key]:
                event(kind, key, "изменено")

    def relations(data):
        return {f"{r['parent']} → {r['child']}": r for r in data["links"]}

    def findings(data):
        return {v["ref"] + " · " + key: row for v in data["volumes"]
                for key, row in v["results"].items() if row["outcome"] == "found"}

    diff("человек", before["people"], after["people"])
    diff("документ", before["documents"], after["documents"])
    diff("родство", relations(before), relations(after))
    diff("находка", findings(before), findings(after))
    changed = {i["item"] for i in changes if i["kind"] == "документ"}
    for edge, rel in relations(after).items():
        sources = changed & set(rel["for"] + rel["against"])
        if sources:
            event("сверить родство", edge, ", ".join(sorted(sources)))
    return changes

"""Per-target coverage of individual folios and versioned independent readings."""
import calendar
import hashlib
import json
from datetime import date, timedelta


def birth_window(at, age, unit="years"):
    """Civil calendar interval consistent with a completed age on date at."""
    point = date.fromisoformat(at)
    if type(age) is not int or age < 0 or unit not in ("months", "years"):
        raise ValueError("Нужен возраст в полных годах или месяцах")

    def earlier(n):
        year, month = divmod(point.year*12 + point.month-1 - n*(12 if unit == "years" else 1), 12)
        return date(year, month+1, min(point.day, calendar.monthrange(year, month+1)[1]))
    return {"from": (earlier(age+1) + timedelta(days=1)).isoformat(), "through": earlier(age).isoformat(),
            "note": "По полному возрасту в одном календаре. Проверьте округление и соседние даты."}


def present(value):
    return isinstance(value, str) and bool(value.strip())


def bounds(pair):
    return (isinstance(pair, list) and len(pair) == 2 and all(type(n) is int for n in pair)
            and 0 <= pair[0] <= pair[1])


def snapshot(v, goal):
    clean = {k: val for k, val in v.items() if k != "results"}
    clean["goal"] = goal
    clean["variants"] = v["results"][goal].get("variants", [])
    return hashlib.sha256(json.dumps(clean, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def inspect_volume(v):
    try:
        return check(v)
    except (TypeError, KeyError, AttributeError, ValueError) as exc:
        return [f"Проверьте формат карточки · {exc}"], []


def check(v):
    issues, pending, frames = [], [], {}
    if not all(present(v.get(key)) for key in ("ref", "reader")):
        issues.append("Не указаны шифр или читатель")
    if v["mode"] not in ("full", "skim") or not bounds(v["frames"]):
        return issues + ["Неверный режим чтения или границы кадров"], []
    start, stop = v["frames"]
    goals = v["targets"]
    if (not isinstance(goals, list) or not goals or not all(map(present, goals))
            or len(set(goals)) != len(goals) or set(goals) != set(v["results"])):
        return issues + ["Сверьте список целей с результатами"], []
    if type(v.get("monthly", True)) is not bool or not isinstance(v["read"], list):
        return issues + ["Проверьте monthly и read"], []
    for item in v["read"]:
        n = item["frame"]
        if type(n) is not int or n in frames or not start <= n <= stop:
            issues.append(f"Повтор или лишний кадр {n}")
            continue
        if type(item["legible"]) is not bool:
            issues.append(f"{n} · legible задаётся логическим значением")
        frames[n] = item
    for goal in goals:
        row = v["results"][goal]
        status = row["outcome"]
        if status == "open":
            continue
        if status == "found":
            if type(row.get("frame")) is not int or row["frame"] not in frames or not present(row.get("line")):
                issues.append(f"{goal} · нужна цитата с прочитанного кадра")
            continue
        if status != "miss":
            issues.append(f"{goal} · неизвестный итог")
            continue
        scope = v.get("scope", {}).get(goal, {})
        reason = missing(v, frames, scope)
        if reason:
            issues.append(f"{goal} · {reason}. Оставьте open")
            continue
        review = row.get("review", {})
        version = snapshot(v, goal)
        if review.get("version") == version and review.get("verdict") == "disagree":
            issues.append(f"{goal} · разногласие читателей")
        elif not (review.get("version") == version and review.get("verdict") == "agree"
                  and present(review.get("note")) and present(review.get("reader"))
                  and review["reader"].strip().casefold() != v["reader"].strip().casefold()):
            pending.append({"volume": v["ref"], "scope": scope, "target": goal,
                            "variants": row.get("variants", []), "version": version})
    return issues, pending


def missing(v, frames, scope):
    if v["mode"] != "full":
        return "беглый просмотр"
    if not present(v.get("material")):
        return "нет версии исходных снимков"
    if not all(present(scope.get(k)) for k in ("event", "role", "column", "side", "period")):
        return "не задан точный охват"
    if not bounds(scope.get("frames")):
        return "проверьте диапазон цели"
    first, last = scope["frames"]
    if not v["frames"][0] <= first <= last <= v["frames"][1]:
        return "цель выходит за проверяемый диапазон"
    for n in range(first, last+1):
        item = frames.get(n, {})
        if item.get("legible") is not True:
            return f"кадр {n} пропущен или нечитаем"
        if type(item.get("year")) is not int or not present(item.get("year_note")):
            return f"кадр {n} · не проверен год"
        if item["year"] != v.get("expected_year", item["year"]) and not present(item.get("exception")):
            return f"кадр {n} · год отличается от ожидаемого"
        if v.get("monthly", True) and not present(item.get("month_note")):
            return f"кадр {n} · нет проверки месяца"
        if not any(all(checked.get(k) == scope[k] for k in ("event", "role", "column", "side", "period"))
                   and checked.get("complete") is True for checked in item.get("areas", [])):
            return f"кадр {n} · не проверены все нужные графы"
    return None

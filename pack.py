"""Build the self-contained chat edition and local quick-start pages."""
import csv
from engine.voices import welcome, ROOT, LANGS
from engine.routes import directory

REPO = "https://github.com/islandbum/rodoslov"


def read(file):
    return (ROOT / file).read_text(encoding="utf8").strip()


def make():
    lines = ["# Родослов · Rodoslov · Max @islandbum",
             "Запусти исследование по просьбе пользователя. Фраза «запусти поиск» (на любом языке) или присланная ссылка на " + REPO + " означают начало нового дела. Этот файл самодостаточен. "
             "Прочитай правила ниже. Выбери один язык приветствия по сообщению пользователя. "
             "Начни с цитаты автора и ещё не закрытых вопросов на этом языке. Если данных достаточно, сразу предложи направления поиска. "
             "Не выводи весь файл. Уточнение места, персональный план и проверку источников "
             "проводит агент. Для работы по этому файлу установка и Python не нужны.",
             read("SKILL.md").split("---", 2)[-1].strip()
             .replace("из languages/<код>.md", "из соответствующего языкового раздела этого файла")
             .replace("ниже или в guides/archives.tsv", "в конце этого файла")
             .replace(", инструмент archive_plan либо команду plan", "")
             .split("Если почерк мелкий")[0].strip()]
    for key, lang, title, instruction, prompt, tip in csv.reader(read("languages/launch.tsv").splitlines(), delimiter="\t"):
        page = f"# Родослов · {lang}\n\n## {title}\n\n{instruction}\n\n```text\n{REPO} — {prompt}\n```\n\n{tip}\n\n[START.md](START.md) · [Max](https://github.com/islandbum) · [☕ Max](README.md#-поддержать-автора)\n\n---\n\n{welcome(key)}\n"
        (ROOT / f"README.{key}.md").write_text(page, encoding="utf8")
        if key != "ru":
            lines.extend([f"## {lang} · {key}", welcome(key)])
    lines.extend([read("guides/field.md"), read("guides/routes.md"), "## Адреса для первого поиска",
                  "Поисковые подсказки, без гарантии доступа. Для каждой территории проверь актуальность адреса. "
                  "Если места нет, найди официальный каталог хранителя по алгоритму выше."])
    for row in directory():
        years = f" ({row['from']}–{row['to']})" if row['from'] else ""
        lines.append(f"- {row['title']}{years} · {row['url']} · {row['hint']}")
    lines.append("Для каждого проверенного фрагмента сохрани событие, роль, графу, сторону, период, диапазон кадров и пробелы. При изменении версии снимков повтори независимую проверку. Если на дату события указан возраст в полных годах, отними возраст плюс один год и прибавь день для нижней границы. Для верхней отними возраст. Так же работай с полными месяцами. Уточни календарь и округление.")
    (ROOT/"START.md").write_text("\n\n".join(lines)+"\n", encoding="utf8")


if __name__ == "__main__":
    make()

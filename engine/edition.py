"""Private print editions made from the same evidence as the audit."""
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, A1, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image, Table
from .case import audit
from .routes import ROOT
from .voices import captions

INK, GOLD, PAPER, MUTED = "#163F39", "#A75C32", "#FBF8F0", "#536961"
COLORS = {"спор": "#A64328", "версия": "#805981", "один источник": "#446786",
          "несколько оснований": INK}


def setup(font, words):
    options = ["/System/Library/Fonts/Supplemental/Georgia.ttf", "C:/Windows/Fonts/georgia.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"]
    options += ["/Library/Fonts/Arial Unicode.ttf", "C:/Windows/Fonts/sylfaen.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for path in ([font] if font else options):
        if not Path(path).is_file():
            continue
        family = TTFont("Family", str(path))
        if all(family.face.charToGlyph.get(ord(c)) for c in set("".join(words.values()))):
            pdfmetrics.registerFont(family)
            return
    raise ValueError("Укажите шрифт с нужным алфавитом через --font")


STATE = {"спор": "dispute", "версия": "theory", "один источник": "one", "несколько оснований": "many"}


def label(person, words=None):
    if person.get("deceased") is not True:
        return (words or captions("ru"))["hidden"]
    return person["name"] + (" · " + person["years"] if person.get("years") else "")


def caption(c, x, y, text, size, color=INK, center=False):
    c.setFillColor(HexColor(color))
    c.setFont("Family", size)
    (c.drawCentredString if center else c.drawString)(x, y, text)


def book(data, base, out, report, t):
    def para(value, size=12, color=INK, gap=10, keep=False):
        style = ParagraphStyle("text", fontName="Family", textColor=HexColor(color),
                               fontSize=size, leading=size * 1.45, spaceAfter=gap, keepWithNext=keep)
        return Paragraph(escape(value).replace("\n", "<br/>"), style)

    def frame(c, doc):
        c.setFillColor(HexColor(PAPER))
        c.rect(0, 0, *A4, fill=1, stroke=0)
        caption(c, 56, 795, "RODOSLOV    /    " + t["chronicle"], 9, GOLD)
        c.setStrokeColor(HexColor("#DAC8AB"))
        c.line(56, 782, 539, 782)
        caption(c, 56, 37, t["private"], 9, MUTED)
        caption(c, 510, 37, str(doc.page).zfill(2), 10, GOLD)

    items = [Spacer(1, 24), para(data["question"], 30, gap=25)]
    for text in data["journal"]:
        items.append(para(text, 11, MUTED))
    items.append(para(t["family"], 21, GOLD, keep=True))
    for p in data["people"].values():
        items.append(para(label(p, t), 15, gap=5, keep=True))
        items.append(para(p.get("story", "") if p.get("deceased") is True else "", 11))
    items += [PageBreak(), para(t["evidence"], 23, gap=18)]
    for rel, state in zip(data["links"], report["links"]):
        pair = "    /    ".join(label(data["people"][rel[k]], t).split(" · ")[0] for k in ("parent", "child"))
        items += [para(pair, 15, keep=True, gap=3),
                  para(t[STATE[state["state"]]] + "    " + ", ".join(rel["for"]) +
                       ("    " + t["against"] + " · " + ", ".join(rel["against"]) if rel["against"] else ""),
                       10, COLORS[state["state"]], keep=True, gap=4), para(rel["why"], 11)]
    items.append(para(t["documents"], 19, GOLD, keep=True))
    for k, d in data["documents"].items():
        items += [para(k + "   /   " + d["where"], 11, keep=True, gap=3),
                  para("«" + d["excerpt"] + "»", 11, MUTED)]
    items += [para(t["next"], 19, GOLD, keep=True), para(data["next"], 11)]
    for row in report["reread"]:
        items.append(para(t["again"] + " · " + row["target"] + " · " + row["volume"], 10))
    for row in report["open"]:
        items.append(para(t["unread"] + " · " + row, 10))

    for photo in data.get("photos", []):
        cells = []
        for key, title in (("original", t["original"]), ("restored", t["restored"])):
            if key not in photo and key == "restored":
                continue
            path = (base / photo[key]).resolve()
            if not path.is_relative_to(base.resolve()) or path.suffix.lower() not in (".jpg", ".jpeg", ".png"):
                raise ValueError("Фото должно быть локальным файлом JPG или PNG внутри дела")
            img = Image(str(path), width=211, height=245, kind="proportional")
            cells.append([img, para(title, 10, GOLD)])
        items += [PageBreak(), para(photo["caption"], 19), Table([cells], colWidths=[228]*len(cells))]
    doc = SimpleDocTemplate(str(out), pagesize=A4, topMargin=84, bottomMargin=65,
                            leftMargin=50, rightMargin=50, title=data["question"], author="Rodoslov · Max @islandbum")
    doc.build(items, onFirstPage=frame, onLaterPages=frame)


def tree(data, root, out, report, t):
    parents = {}
    for rel, state in zip(data["links"], report["links"]):
        parents.setdefault(rel["child"], []).append((rel["parent"], state["state"]))
    nodes, edges = [], []
    leaves = 0

    def place(key, level, state):
        nonlocal leaves
        if len(nodes) >= 600 or level >= 25:
            raise ValueError("Выберите более короткую ветвь для печати")
        idx = len(nodes)
        nodes.append(None)
        children = [place(person, level+1, status) for person, status in parents.get(key, [])]
        if children:
            y = (children[0][1] + children[-1][1]) / 2
        else:
            y = leaves + 0.5
            leaves += 1
        node = (level, y, key, state)
        for child in children:
            edges.append((node, child))
        nodes[idx] = node
        return node

    place(root, 0, "")
    w, h = landscape(A1)
    columns = 1 + max(n[0] for n in nodes)
    dx, dy = (w - 180) / columns, (h - 380) / leaves
    width, height = min(dx * .81, 610), min(dy * .8, 175)
    if height < 54 or width < 124:
        raise ValueError("Ветвь слишком велика для читаемого A1. Выберите другого предка")
    size = min(height / 5, width / 13, 32)
    c = Canvas(str(out), pagesize=(w, h))
    c.setTitle(t["tree"])
    c.setAuthor("Rodoslov · Max @islandbum")
    c.setFillColor(HexColor(PAPER))
    c.rect(0, 0, w, h, fill=1, stroke=0)
    caption(c, 90, h-95, "RODOSLOV     /     " + t["tree"], 25, GOLD)
    caption(c, 90, h-175, label(data["people"][root], t), 45)
    caption(c, 90, 62, t["private"] + "    /    Max · @islandbum", 21, MUTED)

    def xy(n):
        return 90 + dx*(n[0]+.5), h - 245 - n[1]*dy
    for a, b in edges:
        x, y = xy(a)
        u, v = xy(b)
        c.setStrokeColor(HexColor(COLORS[b[3]]))
        c.setLineWidth(3)
        c.bezier(x+width/2, y, (x+u)/2, y, (x+u)/2, v, u-width/2, v)
    for n in nodes:
        x, y = xy(n)
        color = COLORS.get(n[3], INK)
        c.setStrokeColor(HexColor(color))
        c.setFillColor(HexColor("#FFFFFF"))
        c.roundRect(x-width/2, y-height/2, width, height, 13, stroke=1, fill=1)
        lines = label(data["people"][n[2]], t).split(" · ", 1) + [t[STATE[n[3]]] if n[3] else t["start"]]
        for i, line in enumerate(lines):
            f = min(size if i == 0 else size*.7, (width-16)/max(.1, pdfmetrics.stringWidth(line,"Family",1)))
            if f < 7:
                raise ValueError("Сократите подписи или выберите меньшую ветвь")
            caption(c, x, y + ((len(lines)-1)/2-i)*size*1.24 - f*.3, line, f, color, True)
    c.save()


def publish(data, base, target, root, font=None, language="ru"):
    report = audit(data)
    if report["issues"] or root not in data["people"]:
        raise ValueError("Проверьте аудит и начального человека")
    target = target.expanduser().resolve()
    if target == ROOT or ROOT in target.parents:
        raise ValueError("Сохраните издание вне программы")
    t = captions(language)
    setup(font, t)
    import tempfile
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as directory:
        staged = Path(directory)
        tree(data, root, staged/"tree-A1.pdf", report, t)
        book(data, base, staged/"book.pdf", report, t)
        target.mkdir(mode=0o700, exist_ok=False)
        for item in staged.iterdir():
            item.chmod(0o600)
            item.rename(target/item.name)

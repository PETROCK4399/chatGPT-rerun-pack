"""Generate a new biology P1 full paper on the original ZIP PDF."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

import fitz
from fontTools import subset
from fontTools.ttLib import TTFont


SUBJECT = Path(__file__).resolve().parents[3] / "subjects" / "bio"
TEMPLATE = SUBJECT / "examples" / "bio_P2_P1_quiz.pdf"
TEMPLATE_HASH = "58fbf12459c8b4d789caed14a485014bb401c68589e26b764513565d77481f51"
LETTERS = "ABCDE"
ANCHOR = re.compile(r"\{([^{}]+)\}")
ANSWER_BLANK = re.compile(r"_{3,}")
ZIP = re.compile(r"zip\(\[P₁ Q(\d{2})\], \[P₁ Q(\d{2})\]\)")
FIGURE_ZONES = {"Ch9-B", "Ch12-A", "Ch13-A", "Ch14-A", "Ch15-B", "Ch29-B", "Ch30-A"}
TEXT_POSITION = re.compile(rb"1 0 0 1 ([+-]?[\d.]+) ([+-]?[\d.]+) Tm")
BODY, CALL, FUNCTION = 0x1F292B, 0x14523B, 0x7D1A52

FONTS = {
    "ZipSerif": ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", "NotoSerifCJKtc-Regular"),
    "ZipSans": ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "NotoSansCJKtc-Regular"),
    "ZipBold": ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "NotoSansCJKtc-Bold"),
    "ZipSymbols": ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans"),
}


def load_trace():
    config = json.loads((SUBJECT / "config.json").read_text(encoding="utf-8"))
    trace = config["trace"]
    if not re.fullmatch("[A-E]{50}", trace):
        raise ValueError("普生 config.json 的 trace 須為 50 個 A–E 字母。")
    return trace


def init_questions(path, trace):
    items = [
        {"n": n, "讀": "", "題": "", "正解": "", "誘答": [""] * (4 if letter == "E" else 3)}
        for n, letter in enumerate(trace, 1)
    ]
    with path.open("x", encoding="utf-8") as file:
        json.dump({"items": items}, file, ensure_ascii=False, indent=2)
        file.write("\n")


@dataclass(frozen=True)
class Question:
    prompt: str
    stem: str
    anchors: tuple[str, ...]
    choices: tuple[str, ...]


def one_line(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError("欄位需填一行文字。")
    return value.strip()


def parse_question(item, letter):
    if set(item) != {"n", "讀", "題", "正解", "誘答"}:
        raise ValueError("欄位須為 n、讀、題、正解、誘答。")
    prompt = one_line(item["讀"])
    if not re.fullmatch(r"[\u3400-\u9fff]+", prompt) or not re.search(r"何|哪|幾|怎|多少|是否|能否|什麼", prompt):
        raise ValueError("讀須為中文疑問短語，供 @題 與 def 共用。")
    stem = one_line(item["題"])
    anchors = tuple(ANCHOR.findall(stem))
    masked = ANCHOR.sub("…", stem)
    if not 1 <= len(anchors) <= 2 or "{" in masked or "}" in masked or "…" in stem:
        raise ValueError("用 {原字} 各標出一至兩段錨點，挖空由程式處理。")
    if any(not x.strip() or x != x.strip() or ANSWER_BLANK.search(x) for x in anchors):
        raise ValueError("錨點須有原字，且不含答案空格或首尾空白。")
    if len(ANSWER_BLANK.findall(masked)) != 1:
        raise ValueError("題幹須有一處答案空格 _____。")
    distractors = item["誘答"]
    count = 4 if letter == "E" else 3
    if not isinstance(distractors, list) or len(distractors) != count:
        raise ValueError(f"此題的誘答需有 {count} 個。")
    choices = [one_line(text) for text in distractors]
    choices.insert(LETTERS.index(letter), one_line(item["正解"]))
    # Case distinguishes alleles such as Ab and aB.
    if len({" ".join(text.split()) for text in choices}) != len(choices):
        raise ValueError("正解與誘答的文字須互異。")
    return Question(prompt, ANSWER_BLANK.sub("_____", masked), anchors, tuple(choices))


def load_questions(path, trace, zones):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"items"} or not isinstance(data["items"], list):
        raise ValueError('資料格式須為 {"items": [...]}。')
    questions = {}
    errors = []
    for item in data["items"]:
        n = item.get("n") if isinstance(item, dict) else None
        if type(n) is not int or n not in zones or n in questions:
            errors.append(f"題號須為 1–50 且互異，收到 {n!r}。")
            continue
        try:
            questions[n] = parse_question(item, trace[n - 1])
        except ValueError as error:
            errors.append(f"Q{n:02d} {error}")
    if errors:
        raise ValueError("\n".join(errors))
    missing = sorted(set(zones) - questions.keys())
    if missing:
        raise ValueError(f"缺少題號：{', '.join(f'Q{n:02d}' for n in missing)}。")

    transcript = TEMPLATE.with_suffix(".txt").read_text(encoding="utf-8")
    pairs = [(int(a), int(b)) for a, b in ZIP.findall(transcript)]
    if len(pairs) != 19 or len({n for pair in pairs for n in pair}) != 38:
        raise ValueError("原版文字稿須有 19 組 zip。")
    for a, b in pairs:
        qa, qb = questions[a], questions[b]
        if zones[a] != zones[b]:
            raise ValueError(f"原版的 Q{a:02d}、Q{b:02d} 必須在同一區。")
        different = sum(x != y for x, y in zip(qa.anchors, qb.anchors))
        if (qa.prompt, qa.stem, len(qa.anchors), different) != (qb.prompt, qb.stem, len(qb.anchors), 1):
            errors.append(f"Q{a:02d}／Q{b:02d}：讀法和挖空後的題幹須相同，恰好一段錨點不同。")
    for zone in sorted(FIGURE_ZONES):
        if not any(
            re.search(r"\bfigure\b|如圖", " ".join((q.stem, *q.anchors)), re.IGNORECASE)
            for n, q in questions.items() if zones[n] == zone
        ):
            errors.append(f"{zone}：至少一道題須使用原版判讀圖。")
    if errors:
        raise ValueError("\n".join(errors))
    return questions


@dataclass
class Slot:
    number: int
    zone: str
    groups: tuple
    streams: list[int]


def line_text(line):
    return "".join(span["text"] for span in line["spans"])


def slots_on(page):
    lines = [ln for block in page.get_text("dict")["blocks"] for ln in block.get("lines", [])]
    starts = [i for i, line in enumerate(lines) if line_text(line).startswith("題Quiz｜")]
    positions = []
    for ref in page.get_contents():
        match = TEXT_POSITION.search(page.parent.xref_stream(ref))
        if match:
            x, y = map(float, match.groups())
            positions.append((ref, x, page.rect.height - y))

    def color(line):
        return line["spans"][0]["color"]

    slots = []
    for start, end in zip(starts, starts[1:] + [len(lines)]):
        rows = lines[start:end]
        call = next(i for i, line in enumerate(rows) if color(line) == CALL)
        function = next(i for i, line in enumerate(rows) if color(line) == FUNCTION)
        options = next(i for i in range(function + 1, len(rows)) if color(rows[i]) != FUNCTION)
        option_size = rows[options]["spans"][0]["size"]
        after = options
        for line in rows[options:]:
            if color(line) != BODY or abs(line["spans"][0]["size"] - option_size) > 0.01:
                break
            after += 1
        groups = (rows[:call], rows[call:function], rows[function:options], rows[options:after])
        call_text = " ".join(map(line_text, groups[1]))
        match = re.search(r'"(Ch\d+[‑-][A-C])",\s*"P₁\s+Q(\d{2})"', call_text)
        if not match:
            raise ValueError(f"第 {page.number + 1} 頁的原版題位缺少題號。")
        streams = []
        for line in rows[:after]:
            left, _, right, _ = line["bbox"]
            baseline = line["spans"][0]["origin"][1]
            found = [ref for ref, x, y in positions
                     if abs(y - baseline) < 0.025 and left - 0.1 <= x < right + 0.05]
            if not found:
                raise ValueError(f"找不到 Q{match[2]} 的原版文字位置。")
            streams.extend(found)
        slots.append(Slot(int(match[2]), match[1], groups, streams))

    owned = [ref for slot in slots for ref in slot.streams]
    if len(owned) != len(set(owned)):
        raise ValueError(f"第 {page.number + 1} 頁有重疊題位。")
    return slots


def printed_groups(slot, question):
    anchors = json.dumps(question.anchors, ensure_ascii=False)
    call = f'@題("{question.prompt}", {anchors}, "{slot.zone}", "P₁ Q{slot.number:02d}")'
    function = f'def {question.prompt}(): yield {{"值": "□"}}'
    return (
        "題Quiz｜" + question.stem,
        call,
        function,
        [f"{letter}) {text}" for letter, text in zip(LETTERS, question.choices)],
    )


def read_font(path, name):
    if not Path(path).is_file():
        raise ValueError(f"缺少印刷字型 {name}。請安裝 README 所列字型。")
    if path.endswith(".ttc"):
        with TTFont(path, fontNumber=3, lazy=True) as font:
            if font["name"].getDebugName(6) != name:
                raise ValueError(f"{path} 中找不到預期的繁體中文字型 {name}。")
        return TTFont(path, fontNumber=3)
    return TTFont(path)


class Fonts:
    roles = ("ZipSerif", "ZipSans", "ZipBold", "ZipSans")
    colors = (BODY, CALL, FUNCTION, BODY)

    def __init__(self, groups):
        originals = {key: read_font(*face) for key, face in FONTS.items()}
        self.coverage = {
            key: {chr(code) for code in font.getBestCmap()}
            for key, font in originals.items()
        }
        needed = {key: {" "} for key in originals}
        for n, (stem, call, function, options) in groups.items():
            for value, face in zip((stem, call, function, " ".join(options)), self.roles):
                for key, part in self.runs(value, face, n):
                    needed[key].update(part)
        self.buffers = {}
        for key, font in originals.items():
            settings = subset.Options()
            # The source CFF fonts refer to glyph IDs. Keep those IDs in the subset.
            settings.retain_gids = key != "ZipSymbols"
            smaller = subset.Subsetter(options=settings)
            smaller.populate(text="".join(sorted(needed[key])))
            smaller.subset(font)
            buffer = BytesIO()
            font.save(buffer)
            font.close()
            self.buffers[key] = buffer.getvalue()
        self.metrics = {key: fitz.Font(fontbuffer=data) for key, data in self.buffers.items()}

    def runs(self, value, face, n=None):
        last, part = None, ""
        for char in value:
            key = face if char in self.coverage[face] else "ZipSymbols"
            if char not in self.coverage[key]:
                raise ValueError(f"Q{n:02d} 的印刷字型缺字：{char!r}。")
            if part and key != last:
                yield last, part
                part = ""
            last, part = key, part + char
        if part:
            yield last, part

    def width(self, value, face, size):
        return sum(self.metrics[key].text_length(part, fontsize=size)
                   for key, part in self.runs(value, face))

    def wrap(self, text, face, size, width, n):
        lines, line = [], ""
        for word in text.split():
            combined = f"{line} {word}" if line else word
            if self.width(combined, face, size) <= width:
                line = combined
            else:
                if self.width(word, face, size) > width:
                    raise ValueError(f"Q{n:02d} 的字串 {word!r} 超過原版欄寬。")
                lines.append(line)
                line = word
        return [*lines, line]

    def draw(self, page, x, y, text, face, size, color):
        rgb = tuple(((color >> shift) & 255) / 255 for shift in (16, 8, 0))
        for key, part in self.runs(text, face):
            page.insert_text((x, y), part, fontsize=size, fontname=key, color=rgb)
            x += self.metrics[key].text_length(part, fontsize=size)


def span_at(group, i):
    return group[i]["spans"][0]


def layout_question(slot, groups, fonts):
    old = slot.groups
    starts = [span_at(g, 0)["origin"] for g in old]
    sizes = [span_at(g, 0)["size"] for g in old]
    right_edge = 291.2 if starts[0][0] < 298 else 570.1
    line_heights = [
        span_at(g, 1)["origin"][1] - y if len(g) > 1 else size * leading
        for g, (_, y), size, leading in zip(old, starts, sizes, (1.19, 1.16, 1.15, 1.15))
    ]
    gaps = [starts[i + 1][1] - span_at(g, -1)["origin"][1] for i, g in enumerate(old[:-1])]
    last_baseline = span_at(old[-1], -1)["origin"][1]
    options = groups[-1]
    rows = [
        fonts.wrap(text, face, size, right_edge - x, slot.number)
        for text, face, size, (x, _) in zip(groups[:3], fonts.roles[:3], sizes[:3], starts[:3])
    ]
    option_top = starts[0][1] + sum(gaps) + sum((len(lines) - 1) * h for lines, h in zip(rows, line_heights))
    capacity = 1 + int(max(0, last_baseline + 0.7 - option_top) / line_heights[-1])
    max_width = right_edge - starts[-1][0]
    opt_rows = fonts.wrap("  ".join(options), "ZipSans", sizes[-1], max_width, slot.number)
    one_per_option = [row for option in options
                      for row in fonts.wrap(option, "ZipSans", sizes[-1], max_width, slot.number)]
    if len(opt_rows) < len(one_per_option) <= min(capacity, len(old[-1])):
        opt_rows = one_per_option
    rows.append(opt_rows)
    y = starts[0][1]
    result = []
    for i, (lines, (x, _), face, size, color, h) in enumerate(
        zip(rows, starts, fonts.roles, sizes, fonts.colors, line_heights)
    ):
        for line in lines:
            result.append((x, y, line, face, size, color))
            y += h
        if i < len(gaps):
            y += gaps[i] - h
    if result[-1][1] > last_baseline + 0.8:
        raise ValueError(f"Q{slot.number:02d} 超出原版題位。請精簡題幹、錨點或選項。")
    return result


def replace_page(page, slots, plans, fonts):
    original = page.get_contents()
    replaced = {ref for slot in slots for ref in slot.streams}
    for face, buffer in fonts.buffers.items():
        page.insert_font(fontname=face, fontbuffer=buffer)
    replacements = {}
    for slot in slots:
        before = len(page.get_contents())
        for row in plans[slot.number]:
            fonts.draw(page, *row)
        replacements[slot.streams[0]] = page.get_contents()[before:]
    merged = [ref for old in original
              for ref in (replacements.get(old, []) if old in replaced else [old])]
    page.parent.xref_set_key(page.xref, "Contents", "[" + " ".join(f"{ref} 0 R" for ref in merged) + "]")


def render_questions(source, target, trace):
    if target.suffix.lower() != ".pdf" or target.resolve() == TEMPLATE.resolve():
        raise ValueError("請指定另一個 .pdf 檔作為輸出。")
    if sha256(TEMPLATE.read_bytes()).hexdigest() != TEMPLATE_HASH:
        raise ValueError("原版 PDF 與這套題位不符，請核對範本版本。")
    with fitz.open(TEMPLATE) as document:
        pages = [slots_on(page) for page in document]
        flat = [slot for slots in pages for slot in slots]
        if [len(slots) for slots in pages] != [13, 13, 13, 11] or sorted(s.number for s in flat) != list(range(1, 51)):
            raise ValueError("原版須有 4 頁與 50 個獨立題位。")
        zones = {slot.number: slot.zone.replace("‑", "-") for slot in flat}
        questions = load_questions(source, trace, zones)
        groups = {slot.number: printed_groups(slot, questions[slot.number]) for slot in flat}
        fonts = Fonts(groups)
        plans = {}
        errors = []
        for slot in flat:
            try:
                plans[slot.number] = layout_question(slot, groups[slot.number], fonts)
            except ValueError as error:
                errors.append(str(error))
        if errors:
            raise ValueError("\n".join(errors))
        for page, slots in zip(document, pages):
            replace_page(page, slots, plans, fonts)
        pdf = document.tobytes(garbage=4, deflate=True)
    if len(pdf) > 20_000_000:
        raise ValueError("成品超過 20 MB。")
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(pdf)
            file.close()
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="建立含 50 個題位的空白題料 JSON")
    init.add_argument("path", type=Path)
    render = sub.add_parser("render", help="驗收題料並套回原版四頁 PDF")
    render.add_argument("source", type=Path)
    render.add_argument("target", type=Path)
    args = parser.parse_args()
    try:
        trace = load_trace()
        if args.command == "init":
            init_questions(args.path, trace)
            print(f"50 個題位 → {args.path}")
        else:
            render_questions(args.source, args.target, trace)
            print(f"50 題、19 組 zip、A4 直式四頁 → {args.target}")
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()

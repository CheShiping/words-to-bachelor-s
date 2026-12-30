# -*- coding: utf-8 -*-
"""词间日和 · 多词书构建管线。

用法:
    python scripts/build_books.py [输出根目录]

默认输出根目录为 public/data，会生成：

    books/phrases-764.json       专升本真题核心词组（764 条）
    books/words-4449.json        你还在背单词吗（4449 词）
    books/words-freq.json        真题单词频率统计（6649 词 / 4 档 57 组）
    books/phrases-freq.json      真题短语频率统计（463 条 + 形近易混补充 26 条）
    books/verbs-irregular.json    不规则动词表（72 词 / 4 种变化型）
    books/index.json             词书清单（前端只先取这份，再按选择拉对应词书）

原 3500 词书已下架，不再进入清单与构建产物；其源文件（docs/2027专升本零基础3500词汇.md、
scripts/build_catalog.py）仅作历史归档。以后新增词书：写一个 parse_xxx()，
在 build() 里追加一个 JSON 与一条清单记录即可。
所有输出均为确定性生成（无时间戳、无随机），便于 init.sh 做幂等校验。
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MD_PHRASES = os.path.join(ROOT, "docs", "专升本真题核心词组.md")
MD_4449 = os.path.join(ROOT, "docs", "2027专升本英语你还在背单词吗.md")
MD_IRREGULAR = os.path.join(ROOT, "docs", "不规则动词表.md")
WORDS_FREQ_SRC = os.path.join(ROOT, "docs", "真题单词频率统计.json")
PHRASES_FREQ_SRC = os.path.join(ROOT, "docs", "真题短语频率统计.json")
PHRASES_CONFUSABLE_SRC = os.path.join(ROOT, "docs", "真题短语形近易混.json")

PAGE_RE = re.compile(r"^##\s+第\s*(\d+)\s*页\s*·\s*(\d+)\s*[–\-—]\s*(\d+)\s*$")
GROUP_RE_4449 = re.compile(r"^##\s+第\s*(\d+)\s*组\s*·\s*(\d+)\s*[–\-—]\s*(\d+)\s*$")
GROUP_RE_VERBS = re.compile(r"^##\s+第\s*(\d+)\s*组\s*·\s*(.+?)\s*$")
ROW_RE = re.compile(r"^\|\s*(\d+)\s*\|")
APPENDIX_RE = re.compile(r"^##\s+附录\s*A")
TAG_RE = re.compile(r"^\s*([a-z]+)\.")

# 原文释义标签 → 词典库分类（取第一条释义的标签）
CATEGORY_MAP = {
    "usage": "固定用法",
    "phrv": "短语动词",
    "phr": "短语动词",
    "idm": "习语",
    "collocation": "搭配",
    "prep": "介词短语",
    "n": "名词词组",
    "v": "动词词组",
    "a": "形容词词组",
    "adj": "形容词词组",
}


def tidy(text):
    """压缩空白；中文之间的空格去掉（PDF 抽取残留）。"""
    text = re.sub(r"\s+", " ", str(text)).strip()
    return re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", text)


def parse_phrases(md_path):
    """解析 4 列表格：# / Word / Meaning / Example。附录 A 之后一律不读。"""
    with io.open(md_path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    collections = []
    words = []
    page = None
    seen = set()

    for line_no, raw in enumerate(lines, 1):
        line = raw.strip()
        if APPENDIX_RE.match(line):
            break
        m = PAGE_RE.match(line)
        if m:
            number = int(m.group(1))
            first, last = int(m.group(2)), int(m.group(3))
            page = {
                "id": "page-%02d" % number,
                "title": line[3:].strip(),  # 形如「第 1 页 · 1–20」
                "sortOrder": len(collections),
                "wordCount": 0,
                "range": [first, last],
            }
            collections.append(page)
            continue
        if not ROW_RE.match(line):
            continue

        parts = line.split("|")
        if len(parts) != 6:
            raise SystemExit("第 %d 行：表格列数异常（%d 段）: %s" % (line_no, len(parts), line[:120]))
        number = int(parts[1].strip())
        word = tidy(parts[2])
        meaning_raw = parts[3].strip()
        example_raw = parts[4].strip()

        if number in seen:
            raise SystemExit("第 %d 行：编号 %d 重复" % (line_no, number))
        seen.add(number)
        if page is None:
            raise SystemExit("第 %d 行：词条出现在任何页标题之前" % line_no)
        if not word or not meaning_raw or not example_raw:
            raise SystemExit("第 %d 行：Word / Meaning / Example 有空列" % line_no)

        # 多义项：原表格用 <br> 分行，数据层统一成中文分号，UI 零改动
        meaning = "；".join(tidy(part) for part in meaning_raw.split("<br>") if tidy(part))
        if not meaning:
            raise SystemExit("第 %d 行：释义解析后为空" % line_no)

        example_parts = [tidy(part) for part in example_raw.split("<br>") if tidy(part)]
        if len(example_parts) != 2:
            raise SystemExit("第 %d 行：例句应为「英文 + 中文译文」两行，实际 %d 行" % (line_no, len(example_parts)))
        example_en, example_zh = example_parts
        if not re.search(r"[A-Za-z]", example_en) or not re.search(r"[\u4e00-\u9fff]", example_zh):
            raise SystemExit("第 %d 行：例句中英文顺序异常: %s" % (line_no, example_raw[:100]))

        first_tag = TAG_RE.match(meaning.split("；")[0])
        category = CATEGORY_MAP.get(first_tag.group(1), "其他") if first_tag else "其他"

        words.append({
            "id": number,
            "number": number,
            "word": word,
            "meaning": meaning,
            "category": category,
            "collectionId": page["id"],
            "collectionTitle": page["title"],
            "exampleEn": example_en,
            "exampleZh": example_zh,
        })
        page["wordCount"] += 1

    expected = list(range(1, 765))
    if [w["number"] for w in words] != expected:
        missing = [n for n in expected if n not in seen]
        raise SystemExit("编号不连续，缺失: %s" % missing[:20])
    if len(collections) != 39:
        raise SystemExit("页分节数应为 39，实际 %d" % len(collections))
    return collections, words


# 4449 词书首条释义的词性标签 → 词典库分类
POS_CATEGORY_4449 = {
    "n": "名词",
    "v": "动词", "vt": "动词", "vi": "动词",
    "a": "形容词", "adj": "形容词",
    "ad": "副词", "adv": "副词",
    "prep": "介词", "pron": "代词", "det": "限定词",
    "num": "数词", "ord": "序数词",
    "conj": "连词", "int": "感叹词",
    "modal": "情态动词", "vlink": "系动词",
    "aux": "助动词", "art": "冠词", "abbr": "缩略词",
    "usage": "用法", "suff": "后缀", "pref": "前缀",
}


def parse_words_4449(md_path):
    """解析 3 列表格：# / Word / Meaning。附录 A 之后一律不读。

    正文按每 200 词一组分节（GROUP_RE_4449，共 23 组），与词组书的页分节（PAGE_RE）分开；
    共用 ROW_RE / APPENDIX_RE。每条 Meaning 的多义项用 <br> 分行，
    数据层合并成中文分号（与词组书一致，避免把 HTML 带进界面）。首条释义的词性
    标签派生 category；该书原版无音标、无例句，故不写 phonetic / exampleEn。"""
    with io.open(md_path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    collections = []
    words = []
    group = None
    seen = set()

    for line_no, raw in enumerate(lines, 1):
        line = raw.strip()
        if APPENDIX_RE.match(line):
            break
        m = GROUP_RE_4449.match(line)
        if m:
            number = int(m.group(1))
            first, last = int(m.group(2)), int(m.group(3))
            group = {
                "id": "group-%02d" % number,
                "title": line[3:].strip(),
                "sortOrder": len(collections),
                "wordCount": 0,
                "range": [first, last],
            }
            collections.append(group)
            continue
        if not ROW_RE.match(line):
            continue

        parts = line.split("|")
        if len(parts) != 5:
            raise SystemExit("第 %d 行：4449 词表列数异常（%d 段）: %s" % (line_no, len(parts), line[:120]))
        number = int(parts[1].strip())
        word = tidy(parts[2])
        meaning_raw = parts[3].strip()

        if number in seen:
            raise SystemExit("第 %d 行：编号 %d 重复" % (line_no, number))
        seen.add(number)
        if group is None:
            raise SystemExit("第 %d 行：词条出现在任何组标题之前" % line_no)
        if not word or not meaning_raw:
            raise SystemExit("第 %d 行：Word / Meaning 有空列" % line_no)

        senses = [tidy(part) for part in meaning_raw.split("<br>") if tidy(part)]
        meaning = "；".join(senses)
        if not meaning:
            raise SystemExit("第 %d 行：释义解析后为空" % line_no)

        first_tag = TAG_RE.match(senses[0])
        category = POS_CATEGORY_4449.get(first_tag.group(1), "其他") if first_tag else "其他"

        words.append({
            "id": number,
            "number": number,
            "word": word,
            "meaning": meaning,
            "category": category,
            "collectionId": group["id"],
            "collectionTitle": group["title"],
        })
        group["wordCount"] += 1

    expected = list(range(1, 4450))
    if [w["number"] for w in words] != expected:
        missing = [n for n in expected if n not in seen]
        raise SystemExit("4449 词编号不连续，缺失: %s" % missing[:20])
    if len(collections) != 23:
        raise SystemExit("组分节数应为 23，实际 %d" % len(collections))
    if [c["wordCount"] for c in collections] != [200] * 22 + [49]:
        raise SystemExit("分组词数异常: %s" % [c["wordCount"] for c in collections])
    return collections, words


# ---------------------------------------------------------------------------
# 不规则动词书（docs/不规则动词表.md，源自 docs/不规则动词表（竖版）.docx）
# ---------------------------------------------------------------------------
# 四种变化型：AAA（三态同形）/ ABB（过去式=过去分词）/ ABC（三态各不相同）/ ABA（原形=过去分词）
VERB_PATTERNS = [
    ("AAA", "AAA 型 · 三态同形"),
    ("ABB", "ABB 型 · 过去式与过去分词同形"),
    ("ABC", "ABC 型 · 三态各不相同"),
    ("ABA", "ABA 型 · 原形与过去分词同形"),
]
VERB_COUNT = 72
VERB_GROUP_COUNTS = [10, 31, 28, 3]


def parse_irregular_verbs(md_path):
    """解析 5 列表格：# / 中文 / 原形 / 过去式 / 过去分词。附录 A 之后一律不读。

    正文按变化型分节（第 1–4 组：AAA / ABB / ABC / ABA），每条除常规字段外额外带
    past / pastParticiple / pattern，用于前端「三态对照面板」与三态互测题型。
    释义字段给出「中文 + 形态说明」，让这张表在现有卡片结构里也能读懂。"""
    with io.open(md_path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    collections = []
    words = []
    group = None
    seen = set()

    for line_no, raw in enumerate(lines, 1):
        line = raw.strip()
        if APPENDIX_RE.match(line):
            break
        m = GROUP_RE_VERBS.match(line)
        if m:
            number = int(m.group(1))
            title = m.group(2).strip()
            key = title.split()[0] if title else ""
            if key not in [p[0] for p in VERB_PATTERNS]:
                raise SystemExit("第 %d 行：未知的变化型分组「%s」" % (line_no, title))
            group = {
                "id": "verb-%02d" % number,
                "title": line[3:].strip(),
                "sortOrder": len(collections),
                "wordCount": 0,
                "range": [0, 0],
                "pattern": key,
            }
            collections.append(group)
            continue
        if not ROW_RE.match(line):
            continue

        parts = line.split("|")
        if len(parts) != 7:
            raise SystemExit("第 %d 行：不规则动词表列数异常（%d 段）: %s" % (line_no, len(parts), line[:120]))
        number = int(parts[1].strip())
        zh = tidy(parts[2])
        base = tidy(parts[3])
        past = tidy(parts[4])
        past_participle = tidy(parts[5])

        if number in seen:
            raise SystemExit("第 %d 行：编号 %d 重复" % (line_no, number))
        seen.add(number)
        if group is None:
            raise SystemExit("第 %d 行：词条出现在任何组标题之前" % line_no)
        if not zh or not base or not past or not past_participle:
            raise SystemExit("第 %d 行：中文 / 原形 / 过去式 / 过去分词 有空列" % line_no)
        if not re.match(r"^[a-z]+$", base):
            raise SystemExit("第 %d 行：原形不是小写单词: %s" % (line_no, base))

        key = group["pattern"]
        if key == "AAA" and not (base == past == past_participle):
            raise SystemExit("第 %d 行：AAA 型三种形态应相同: %s / %s / %s" % (line_no, base, past, past_participle))
        if key == "ABB" and not (past == past_participle and base != past):
            raise SystemExit("第 %d 行：ABB 型应「过去式=过去分词≠原形」: %s / %s / %s" % (line_no, base, past, past_participle))
        if key == "ABC" and len({base, past, past_participle}) != 3:
            raise SystemExit("第 %d 行：ABC 型三种形态应各不相同: %s / %s / %s" % (line_no, base, past, past_participle))
        if key == "ABA" and not (base == past_participle and base != past):
            raise SystemExit("第 %d 行：ABA 型应「原形=过去分词≠过去式」: %s / %s / %s" % (line_no, base, past, past_participle))

        group["range"] = [group["range"][0] or number, number]
        words.append({
            "id": number,
            "number": number,
            "word": base,
            "meaning": zh,
            "category": key,
            "collectionId": group["id"],
            "collectionTitle": group["title"],
            "past": past,
            "pastParticiple": past_participle,
            "pattern": key,
        })
        group["wordCount"] += 1

    expected = list(range(1, VERB_COUNT + 1))
    if [w["number"] for w in words] != expected:
        missing = [n for n in expected if n not in seen]
        raise SystemExit("不规则动词编号不连续，缺失: %s" % missing[:20])
    if len(collections) != len(VERB_PATTERNS):
        raise SystemExit("不规则动词分组数应为 %d，实际 %d" % (len(VERB_PATTERNS), len(collections)))
    if [c["wordCount"] for c in collections] != VERB_GROUP_COUNTS:
        raise SystemExit("不规则动词分组词数异常: %s" % [c["wordCount"] for c in collections])
    if [c["pattern"] for c in collections] != [p[0] for p in VERB_PATTERNS]:
        raise SystemExit("不规则动词分组顺序异常: %s" % [c["pattern"] for c in collections])
    return collections, words


# ---------------------------------------------------------------------------
# 真题词频书源数据（docs/真题单词频率统计.json 等，由 25 省真题语料统计得到）
# ---------------------------------------------------------------------------
FREQ_WORD_UNIT = 120
# 与 PDF 四部分一致：高频 ≥50 / 中频 20–49 / 低频 1–19 / 超纲（不在 4449 词表）
FREQ_WORD_BANDS = [
    ("high", "高频词", 1200),
    ("mid", "中频词", 860),
    ("low", "低频词", 2080),
    ("out", "超纲词", 2509),
]
POS_CATEGORY_FREQ = dict(POS_CATEGORY_4449)
POS_CATEGORY_FREQ.update({"interj": "感叹词", "det": "限定词", "pl": "名词"})
POS_HEAD_RE = re.compile(r"^\s*([a-z]+(?:[./&][a-z]+)*)\.")

FREQ_PHRASE_UNIT = 40
FREQ_PHRASE_CATS = [
    ("verb", "动词短语", 268),
    ("prep", "介词与连词短语", 108),
    ("adj", "形容词短语", 54),
    ("fixed", "固定搭配与句型", 33),
]
FREQ_PHRASE_EXTRA_CAT = "形近易混短语"
FREQ_PHRASE_EXTRA_COUNT = 26


def normalize_meaning(value):
    """词频源释义用换行分隔多个词性义项；数据层统一成中文分号，与其它词书一致。"""
    lines = [tidy(part).rstrip("；; ") for part in str(value).replace("\r", "").split("\n")]
    return "；".join(part for part in lines if part)


def pos_category(meaning, table):
    m = POS_HEAD_RE.match(meaning)
    if not m:
        return "其他"
    first = re.split(r"[./&]", m.group(1))[0]
    return table.get(first, "其他")


def freq_band_of(entry):
    if not entry.get("syllabus"):
        return "out"
    freq = int(entry["freq"])
    if freq >= 50:
        return "high"
    if freq >= 20:
        return "mid"
    return "low"


def parse_words_freq(json_path):
    """解析 docs/真题单词频率统计.json → 四档 57 个单元（每 120 词一组）。

    编号按全书顺序 1..6649 连续（高频→中频→低频→超纲），频次保留在 freq 字段；
    每档词按频次降序，分区名写入 section（供首页长期学习路径使用）。"""
    entries = read_json(json_path).get("entries", [])
    expected_total = sum(count for _, _, count in FREQ_WORD_BANDS)
    if len(entries) != expected_total:
        raise SystemExit("word-freq 词条数应为 %d，实际 %d" % (expected_total, len(entries)))

    collections = []
    words = []
    seen = set()
    number = 0
    for band_key, band_title, expected in FREQ_WORD_BANDS:
        items = [e for e in entries if freq_band_of(e) == band_key]
        if len(items) != expected:
            raise SystemExit("%s 词数应为 %d，实际 %d" % (band_title, expected, len(items)))
        for i in range(len(items) - 1):
            if int(items[i]["freq"]) < int(items[i + 1]["freq"]):
                raise SystemExit("%s 未按频次降序：%s" % (band_title, items[i]["word"]))
        for start in range(0, len(items), FREQ_WORD_UNIT):
            chunk = items[start:start + FREQ_WORD_UNIT]
            first = number + 1
            last = number + len(chunk)
            unit_no = start // FREQ_WORD_UNIT + 1
            cid = "%s-%02d" % (band_key, unit_no)
            ctitle = "%s · 第 %d–%d 词" % (band_title, first, last)
            collections.append({
                "id": cid,
                "title": ctitle,
                "section": band_title,
                "sortOrder": len(collections),
                "wordCount": len(chunk),
                "range": [first, last],
            })
            for entry in chunk:
                word = tidy(entry["word"])
                meaning = normalize_meaning(entry["meaning"])
                if not word or not meaning:
                    raise SystemExit("word-freq 第 %d 条有空字段" % (number + 1))
                key = word.lower()
                if key in seen:
                    raise SystemExit("word-freq 单词重复：%s" % word)
                seen.add(key)
                number += 1
                words.append({
                    "id": number,
                    "number": number,
                    "word": word,
                    "meaning": meaning,
                    "category": pos_category(meaning, POS_CATEGORY_FREQ),
                    "collectionId": cid,
                    "collectionTitle": ctitle,
                    "section": band_title,
                    "freq": int(entry["freq"]),
                })

    expected_units = sum((count + FREQ_WORD_UNIT - 1) // FREQ_WORD_UNIT for _, _, count in FREQ_WORD_BANDS)
    if len(collections) != expected_units or number != expected_total:
        raise SystemExit("word-freq 单元数异常：%d 单元 / %d 词" % (len(collections), number))
    return collections, words


def parse_phrases_freq(json_path, confusable_path):
    """解析 docs/真题短语频率统计.json + 形近易混补充。

    主表 463 条按四类分组、每 40 条一组（13 个单元）；第五部分形近易混里
    未出现在主表的 26 条补成「形近易混短语」单元（不与主表重复），共 489 条。
    编号按全书顺序 1..489 连续，频次写入 freq，用法提示写入可选 hint。"""
    phrases = read_json(json_path)
    expected_total = sum(count for _, _, count in FREQ_PHRASE_CATS)
    if len(phrases) != expected_total:
        raise SystemExit("phrase-freq 条数应为 %d，实际 %d" % (expected_total, len(phrases)))

    collections = []
    words = []
    seen = set()
    number = 0

    def add_phrase(phrase, meaning):
        if not phrase or not meaning:
            raise SystemExit("phrase-freq 有空词条")
        key = phrase.lower()
        if key in seen:
            raise SystemExit("phrase-freq 短语重复：%s" % phrase)
        seen.add(key)

    def make_unit(cat_key, cat_title, items, category, collection_title=None):
        nonlocal number
        for start in range(0, len(items), FREQ_PHRASE_UNIT):
            chunk = items[start:start + FREQ_PHRASE_UNIT]
            first = number + 1
            last = number + len(chunk)
            unit_no = start // FREQ_PHRASE_UNIT + 1
            cid = "%s-%02d" % (cat_key, unit_no)
            ctitle = collection_title or "%s · 第 %d–%d 条" % (cat_title, first, last)
            collections.append({
                "id": cid,
                "title": ctitle,
                "sortOrder": len(collections),
                "wordCount": len(chunk),
                "range": [first, last],
            })
            for item in chunk:
                number += 1
                word = {
                    "id": number,
                    "number": number,
                    "word": item["phrase"],
                    "meaning": item["meaning"],
                    "category": category,
                    "collectionId": cid,
                    "collectionTitle": ctitle,
                    "freq": int(item["freq"]),
                }
                if item.get("hint"):
                    word["hint"] = item["hint"]
                words.append(word)

    for cat_key, cat_title, expected in FREQ_PHRASE_CATS:
        items = [p for p in phrases if p.get("cat") == cat_title]
        if len(items) != expected:
            raise SystemExit("%s 条数应为 %d，实际 %d" % (cat_title, expected, len(items)))
        for i in range(len(items) - 1):
            if int(items[i]["freq"]) < int(items[i + 1]["freq"]):
                raise SystemExit("%s 未按频次降序：%s" % (cat_title, items[i]["phrase"]))
        normalized = []
        for p in items:
            phrase = tidy(p["phrase"])
            meaning = tidy(p["meaning"])
            add_phrase(phrase, meaning)
            hint = tidy(p.get("hint") or "")
            normalized.append({"phrase": phrase, "meaning": meaning, "freq": p["freq"], "hint": hint})
        make_unit(cat_key, cat_title, normalized, cat_title)

    # 第五部分：形近易混里主表没收的短语单独成补充单元
    extras = []
    for group in read_json(confusable_path):
        gtitle = tidy(group.get("title", ""))
        gsub = tidy(group.get("sub", ""))
        for item in group.get("items", []):
            phrase = tidy(item["phrase"])
            if phrase.lower() in seen:
                continue
            meaning = tidy(item["meaning"])
            hint = ("同组对比 · %s：%s" % (gtitle, gsub)) if gsub else ("同组对比 · %s" % gtitle)
            extras.append({"phrase": phrase, "meaning": meaning, "freq": int(item["freq"]), "hint": hint})
            seen.add(phrase.lower())
    if len(extras) != FREQ_PHRASE_EXTRA_COUNT:
        raise SystemExit("形近易混补充应为 %d 条，实际 %d" % (FREQ_PHRASE_EXTRA_COUNT, len(extras)))
    make_unit(
        "confusable", FREQ_PHRASE_EXTRA_CAT, extras, FREQ_PHRASE_EXTRA_CAT,
        collection_title="%s · 补充 %d 条" % (FREQ_PHRASE_EXTRA_CAT, len(extras)),
    )

    expected_units = sum((count + FREQ_PHRASE_UNIT - 1) // FREQ_PHRASE_UNIT for _, _, count in FREQ_PHRASE_CATS) + 1
    if len(collections) != expected_units or number != expected_total + len(extras):
        raise SystemExit("phrase-freq 单元数异常：%d 单元 / %d 条" % (len(collections), number))
    return collections, words


def write_json(path, data):
    out_dir = os.path.dirname(os.path.abspath(path))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    with io.open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def read_json(path):
    with io.open(path, encoding="utf-8") as f:
        return json.load(f)


def build(out_root):
    out_root = os.path.abspath(out_root)
    phrases_path = os.path.join(out_root, "books", "phrases-764.json")
    words_4449_path = os.path.join(out_root, "books", "words-4449.json")
    words_freq_path = os.path.join(out_root, "books", "words-freq.json")
    phrases_freq_path = os.path.join(out_root, "books", "phrases-freq.json")
    verbs_irregular_path = os.path.join(out_root, "books", "verbs-irregular.json")
    index_path = os.path.join(out_root, "books", "index.json")

    # 1) 真题词组书
    collections, words = parse_phrases(MD_PHRASES)
    write_json(phrases_path, {
        "catalogIdVersion": 2,
        "bookId": "phrases-764",
        "source": os.path.basename(MD_PHRASES),
        "collections": collections,
        "words": words,
    })

    # 2) 你还在背单词吗（4449 词）
    collections_4449, words_4449 = parse_words_4449(MD_4449)
    write_json(words_4449_path, {
        "catalogIdVersion": 2,
        "bookId": "words-4449",
        "source": os.path.basename(MD_4449),
        "collections": collections_4449,
        "words": words_4449,
    })

    # 3) 真题单词频率统计（6649 词 / 四档 57 个单元）
    collections_wf, words_wf = parse_words_freq(WORDS_FREQ_SRC)
    write_json(words_freq_path, {
        "catalogIdVersion": 2,
        "bookId": "words-freq",
        "source": os.path.basename(WORDS_FREQ_SRC),
        "collections": collections_wf,
        "words": words_wf,
    })

    # 4) 真题短语频率统计（463 条 + 形近易混补充 26 条 = 489 条 / 14 个单元）
    collections_pf, words_pf = parse_phrases_freq(PHRASES_FREQ_SRC, PHRASES_CONFUSABLE_SRC)
    write_json(phrases_freq_path, {
        "catalogIdVersion": 2,
        "bookId": "phrases-freq",
        "source": os.path.basename(PHRASES_FREQ_SRC),
        "collections": collections_pf,
        "words": words_pf,
    })

    # 5) 不规则动词表（72 词 / 4 种变化型）
    collections_vi, words_vi = parse_irregular_verbs(MD_IRREGULAR)
    write_json(verbs_irregular_path, {
        "catalogIdVersion": 2,
        "bookId": "verbs-irregular",
        "source": os.path.basename(MD_IRREGULAR),
        "collections": collections_vi,
        "words": words_vi,
    })

    # 6) 词书清单（前端唯一入口，元信息由这里统一提供；3500 词书已下架，不再列入）
    index = {
        "manifestVersion": 1,
        "defaultBookId": "phrases-764",
        "books": [
            {
                "id": "phrases-764",
                "name": "专升本真题核心词组",
                "shortName": "真题词组",
                "subtitle": "历年真题高频搭配",
                "description": "764 个真题词组，按原书 39 页分节；每条配英文例句与中文译文，边读边记。",
                "dataUrl": "/data/books/phrases-764.json",
                "wordCount": len(words),
                "collectionCount": len(collections),
                "hasSections": False,
                "spellingEnabled": False,
                "categoryLabel": "全部分类",
                "accent": "gold",
                "order": 1,
            },
            {
                "id": "words-4449",
                "name": "2027 专升本英语 你还在背单词吗",
                "shortName": "4449 词",
                "subtitle": "分组默写的高频词",
                "description": "4449 个高频词按每 200 词一组分为 23 组；含词性与多条释义，边听边默写。",
                "dataUrl": "/data/books/words-4449.json",
                "wordCount": len(words_4449),
                "collectionCount": len(collections_4449),
                "hasSections": False,
                "spellingEnabled": True,
                "categoryLabel": "全部词性",
                "accent": "pink",
                "order": 2,
            },
            {
                "id": "words-freq",
                "name": "真题单词频率统计",
                "shortName": "真题词频",
                "subtitle": "25 省真题 · 按频次四档",
                "description": "25 省历年真题统计的 6,649 个单词，按高频 / 中频 / 低频 / 超纲四档、每 120 词一组编排；按真题出现频次从高到低排列，带核心释义。",
                "dataUrl": "/data/books/words-freq.json",
                "wordCount": len(words_wf),
                "collectionCount": len(collections_wf),
                "hasSections": True,
                "spellingEnabled": True,
                "categoryLabel": "全部词性",
                "accent": "pink",
                "order": 3,
                "startFromFirst": True,
            },
            {
                "id": "phrases-freq",
                "name": "真题短语频率统计",
                "shortName": "短语词频",
                "subtitle": "25 省真题 · 按类按频次",
                "description": "25 省历年真题里的 463 条高频短语，按动词 / 介词连词 / 形容词 / 固定搭配四类、每 40 条一组编排；另补 26 条形近易混对照，共 489 条，带真题频次与用法提示。",
                "dataUrl": "/data/books/phrases-freq.json",
                "wordCount": len(words_pf),
                "collectionCount": len(collections_pf),
                "hasSections": False,
                "spellingEnabled": False,
                "categoryLabel": "全部分类",
                "accent": "gold",
                "order": 4,
                "startFromFirst": True,
            },
            {
                "id": "verbs-irregular",
                "name": "专升本英语 · 不规则动词表",
                "shortName": "不规则动词",
                "subtitle": "AAA / ABB / ABC / ABA 四型对照",
                "description": "72 个必背不规则动词，按 AAA（三态同形）、ABB（过去式=过去分词）、ABC（三态各不相同）、ABA（原形=过去分词）四种变化型分组；每条并列三态，背形态不如背规律。",
                "dataUrl": "/data/books/verbs-irregular.json",
                "wordCount": len(words_vi),
                "collectionCount": len(collections_vi),
                "hasSections": False,
                "spellingEnabled": True,
                "categoryLabel": "全部变化型",
                "accent": "gold",
                "order": 5,
                "startFromFirst": True,
                "verbFormsEnabled": True,
                "verbQuizEnabled": True,
            },
        ],
    }
    write_json(index_path, index)

    cats = {}
    for w in words:
        cats[w["category"]] = cats.get(w["category"], 0) + 1
    print("phrases: pages=%d words=%d categories=%s" % (len(collections), len(words), sorted(cats.items(), key=lambda kv: -kv[1])))
    cats_4449 = {}
    for w in words_4449:
        cats_4449[w["category"]] = cats_4449.get(w["category"], 0) + 1
    print("words-4449: pages=%d words=%d categories=%s" % (len(collections_4449), len(words_4449), sorted(cats_4449.items(), key=lambda kv: -kv[1])))
    cats_wf = {}
    for w in words_wf:
        cats_wf[w["category"]] = cats_wf.get(w["category"], 0) + 1
    print("words-freq: units=%d words=%d categories=%s" % (len(collections_wf), len(words_wf), sorted(cats_wf.items(), key=lambda kv: -kv[1])))
    cats_pf = {}
    for w in words_pf:
        cats_pf[w["category"]] = cats_pf.get(w["category"], 0) + 1
    print("phrases-freq: units=%d words=%d categories=%s" % (len(collections_pf), len(words_pf), sorted(cats_pf.items(), key=lambda kv: -kv[1])))
    cats_vi = {}
    for w in words_vi:
        cats_vi[w["category"]] = cats_vi.get(w["category"], 0) + 1
    print("verbs-irregular: groups=%d words=%d categories=%s" % (len(collections_vi), len(words_vi), sorted(cats_vi.items(), key=lambda kv: -kv[1])))
    print("manifest: %s" % ", ".join("%s(%d)" % (b["id"], b["wordCount"]) for b in index["books"]))
    print("output: %s" % out_root)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "public", "data"))

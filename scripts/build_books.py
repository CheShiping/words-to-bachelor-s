# -*- coding: utf-8 -*-
"""词间日和 · 多词书构建管线。

用法:
    python scripts/build_books.py [输出根目录]

默认输出根目录为 public/data，会生成：

    books/phrases-764.json       专升本真题核心词组（764 条）
    books/words-freq.json        真题单词频率统计（6665 词 / 4 档 35 组 + 词义辨析补充组）
    books/phrases-freq.json      真题短语频率统计（463 条 + 形近易混补充 26 条 + 词义辨析补充组）
    books/verbs-irregular.json    不规则动词表（72 词 / 4 种变化型）
    books/core-words.json         核心词（个人笔记 / 2 单元 / 含用法提示）
    books/index.json             词书清单（前端只先取这份，再按选择拉对应词书）

已下架（不再写入产物与清单，源文件与解析器仅作历史归档）：
- 原 3500 词书：docs/2027专升本零基础3500词汇.md、scripts/build_catalog.py
- 原《2027 专升本英语 你还在背单词吗》（words-4449）：docs/2027专升本英语你还在背单词吗.md。
  其词表仍由 parse_words_4449() 解析，只作为词义辨析差集的历史收录参照（不写盘），
  保证下架后两本词频书的数据与进度编号不因参照变化而漂移。
以后新增词书：写一个 parse_xxx()，在 build() 里追加一个 JSON 与一条清单记录即可。
所有输出均为确定性生成（无时间戳、无随机），便于 init.sh 做幂等校验。
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MD_PHRASES = os.path.join(ROOT, "docs", "专升本真题核心词组.md")
# words-4449 词书已下架；此 md 仅作归档与词义辨析差集参照，不再生成公开数据
MD_4449 = os.path.join(ROOT, "docs", "2027专升本英语你还在背单词吗.md")
MD_IRREGULAR = os.path.join(ROOT, "docs", "不规则动词表.md")
CORE_WORDS_SRC = os.path.join(ROOT, "docs", "核心词.txt")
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
# 核心词书（docs/核心词.txt）
# ---------------------------------------------------------------------------
# 源文件是手写笔记：分隔符混用（制表符 / 多空格）、有整行的补充说明、
# 有明显拼写错误、还有同义并列词头。解析分三层：
#   1) 主条目行：切出「英文词头 + 中文释义」；
#   2) 补充说明行：成对出现的「英文 + 中文」提升为独立词条，其余作为上一条的提示；
#   3) 收尾清洗：修正拼写、合并同词头、把词性标记并入释义。
CORE_UNIT_RE = re.compile(r"^第([一二三四五六七八九十\d]+)单元\s*$")
CORE_CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
CORE_CJK = re.compile(r"[\u4e00-\u9fff]")
CORE_LATIN = re.compile(r"[A-Za-z][A-Za-z'\-/.]*")
CORE_CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")
CORE_POS_RE = re.compile(r"^(%s)\." % "|".join(POS_CATEGORY_4449), re.I)

# 手写笔记里的错拼：只收「确认是错拼」的条目，避免误改正常变形（peoples/times 等不算错）
CORE_HEAD_FIX = {
    "infulence": "influence",
    "universtiy": "university",
    "indentity": "identity",
    "reequest": "request",
    "responsiblity": "responsibility",
    "sence": "sense",
    "rize": "rise",
    "whay": "why",
    "greateful": "grateful",
    "liveing": "living",
    "popularit": "popularity",
    "connecte": "connected",
    "willl": "will",
    "develoing": "developing",
    "konwn": "known",
}
# 释义里的同音错字
CORE_MEANING_FIX = {
    "话费某人时间做某事": "花费某人时间做某事",
    "话费金钱在某物": "花费金钱在某物",
    "话费": "花费",
}
# 笔记里只写了词头没写释义的两条，从已有词书补释义
CORE_MEANING_FALLBACK = {
    "underlined": "vt. 在…下画线；强调，突出",
    "survive an earthquake": "survive an earthquake 在地震中幸存",
}


def core_tokenize(text):
    """切成 (类型, 文本)：L=拉丁词块、C=中文块、O=其它单字符。"""
    out = []
    i = 0
    while i < len(text):
        m = CORE_LATIN.match(text, i)
        if m:
            out.append(("L", m.group(0)))
            i = m.end()
            continue
        m = CORE_CJK_RUN.match(text, i)
        if m:
            out.append(("C", m.group(0)))
            i = m.end()
            continue
        out.append(("O", text[i]))
        i += 1
    return out


def core_note_pairs(text):
    """从补充说明行里抽 (英文, 中文) 词条对。

    只认「拉丁短语 + 紧跟中文块」的结构，因此像「否定词（never、hardly）放句首」
    这类纯说明不会误判成词条；说明里的词性标记（v.要求）会并进释义。"""
    tokens = core_tokenize(text)
    pairs = []
    i = 0
    while i < len(tokens):
        if tokens[i][0] != "L":
            i += 1
            continue
        # 收集连续拉丁词（允许空格分隔），尾部 ... 记进词头
        parts = [tokens[i][1]]
        j = i + 1
        dots = ""
        while j < len(tokens):
            if tokens[j][0] == "O" and tokens[j][1] in " \t":
                k = j
                while k < len(tokens) and tokens[k][0] == "O" and tokens[k][1] in " \t":
                    k += 1
                if k < len(tokens) and tokens[k][0] == "L":
                    parts.append(tokens[k][1])
                    j = k + 1
                    continue
                j = k
                break
            if tokens[j][0] == "O" and tokens[j][1] == ".":
                dots += "."
                j += 1
                continue
            break
        head = (" ".join(parts) + dots).strip()
        pos = None
        mpos = CORE_POS_RE.fullmatch(parts[-1])
        if mpos:
            head = " ".join(parts[:-1]).strip()
            pos = mpos.group(1) + "."
        # 词头后应紧跟中文块
        k = j
        while k < len(tokens) and tokens[k][0] == "O" and tokens[k][1] in " \t":
            k += 1
        if k < len(tokens) and tokens[k][0] == "C":
            m = k + 1
            while m < len(tokens) and tokens[m][0] == "C":
                m += 1
            meaning = "".join(v for _, v in tokens[k:m])
            if head:
                pairs.append((head, (pos + " " if pos else "") + meaning))
            i = m
            continue
        i = j
    return pairs


def core_fix_head(head):
    """修正错拼：显式表优先；词典里已有的按词典写法归一。

    顺带把全角括号统一成半角（与其它词书一致），书名号【】只去掉不替换。"""
    head = re.sub(r"\s+", " ", head.strip()).strip("【】").strip()
    head = head.replace("（", "(").replace("）", ")")
    low = head.lower()
    if low in CORE_HEAD_FIX:
        return CORE_HEAD_FIX[low]
    if " " in head:
        return " ".join(CORE_HEAD_FIX.get(t.lower(), t) for t in head.split(" "))
    return head


def core_split_pos(head, meaning):
    """把词头尾部的词性标记（如「online adj.」）挪进释义；顺带清掉书名号。

    词头里的「= 右半边」（如「be far from = not」）也挪进释义，
    否则会变成一条名为「be far from = not」的怪词头。
    词头带「=」时，中文释义在前、英文等价说法在后（远非 = not）。"""
    meaning = meaning.strip()
    head = re.sub(r"\s+", " ", head.strip().strip("【】").strip())
    if "=" in head:
        left, right = head.split("=", 1)
        right = right.strip().strip("=").strip()
        if right:
            meaning = ("%s = %s" % (meaning, right)).strip() if meaning else right
        head = left.strip()
    m = re.search(r"\s+(%s)\s*\.\s*$" % "|".join(POS_CATEGORY_4449), head, re.I)
    if m:
        head = head[: m.start()].strip()
        meaning = (m.group(1) + ". " + meaning).strip() if meaning else m.group(1) + "."
    meaning = meaning.strip().strip("】").strip()
    meaning = re.sub(r"[；;，,、\s]+$", "", meaning)
    for src, dst in CORE_MEANING_FIX.items():
        meaning = meaning.replace(src, dst)
    return head, meaning


def core_group_split(head):
    """同义并列词头（corn,crop,grain）拆成多条，各自沿用同一释义。"""
    if not re.search(r"[、,]", head):
        return [head]
    parts = [p.strip() for p in re.split(r"[、,]", head) if p.strip()]
    if len(parts) < 2:
        return [head]
    for p in parts:
        if not re.fullmatch(r"[A-Za-z][A-Za-z\- ]*", p) or len(p) < 2:
            return [head]
    return parts


def core_category(meaning, head):
    """分类：释义里的词性标记优先，其次按词头形态猜（短语 / 单词）。"""
    m = CORE_POS_RE.match(meaning.strip())
    if m:
        return POS_CATEGORY_4449.get(m.group(1).lower(), "其他")
    if " " in head.strip():
        return "词组"
    return "单词"


def core_meaning_key(meaning):
    """释义去重用的比较键：剥掉词性前缀与空白，只看实际中文内容。

    这样「提升」与「v.提升」算同一条，「v.提升」与「n.提升」仍是两条。"""
    text = meaning.strip()
    m = CORE_POS_RE.match(text)
    if m:
        text = text[m.end():].strip()
    text = re.sub(r"[\s；;，,、]+", "", text)
    return text


def core_merge_meanings(meanings):
    """合并同一词头的多条释义：去重（忽略词性前缀）、保留首次出现的顺序。"""
    out = []
    keys = set()
    for m in meanings:
        if not m:
            continue
        m = m.strip()
        m = re.sub(r"[；;，,、\s]+$", "", m)
        key = core_meaning_key(m)
        if not key:
            continue
        if key in keys:
            continue
        keys.add(key)
        out.append(m)
    return "；".join(out)


def parse_core_words(txt_path):
    """解析 docs/核心词.txt（个人笔记）→ 两单元的词书数据。

    返回 (collections, words)。每条含 meaning（中文释义，可多条用「；」并）、
    category（词性 / 单词 / 词组）、可选 hint（笔记里的补充说明）。"""
    with io.open(txt_path, encoding="utf-8") as f:
        raw = f.read()

    unit = 0
    entries = []       # {unit, head, meaning}
    notes = []         # (unit, 归属条目下标, 文本)
    for line in raw.split("\n"):
        s = line.rstrip("\r").strip()
        if not s:
            continue
        mu = CORE_UNIT_RE.match(s)
        if mu:
            tok = mu.group(1)
            unit = CORE_CN_NUM[tok] if tok in CORE_CN_NUM else int(tok)
            continue
        if "\t" in line:
            parts = [p.strip() for p in re.split(r"\t+", line) if p.strip()]
            head_parts = []
            k = 0
            while k < len(parts) and not CORE_CJK.search(parts[k]):
                head_parts.append(parts[k])
                k += 1
            if not head_parts:
                notes.append((unit, len(entries) - 1, tidy(" ".join(parts))))
                continue
            head = " ".join(head_parts)
            meaning = tidy(" ".join(parts[k:]))
        else:
            m = CORE_CJK.search(s)
            if not m or m.start() == 0:
                notes.append((unit, len(entries) - 1, tidy(s)))
                continue
            head = s[: m.start()].strip()
            meaning = tidy(s[m.start():])
        head, meaning = core_split_pos(head, meaning)
        if not head:
            continue
        for g in core_group_split(head):
            entries.append({"unit": unit, "head": g, "meaning": meaning})

    # 补充说明行：成对的「英文 + 中文」提升为独立词条，其余作为上一条的提示
    promoted = []
    hints = {}
    for note_unit, idx, text in notes:
        if idx < 0:
            continue
        pairs = core_note_pairs(text)
        for h, m in pairs:
            h2, m2 = core_split_pos(h, m)
            if h2:
                promoted.append({"unit": note_unit, "head": h2, "meaning": m2})
        if text:
            hints.setdefault(idx, []).append(text)

    # 同词头合并（多条释义用「；」并），保持首次出现的顺序
    # 合并前先修正错拼，这样 universtiy 与 university 才会并成一条
    merged = {}
    order = []
    for e in entries + promoted:
        head = core_fix_head(e["head"])
        key = head.lower()
        if key not in merged:
            merged[key] = {"unit": e["unit"], "head": head, "meanings": [], "notes": []}
            order.append(key)
        if e["meaning"] and e["meaning"] not in merged[key]["meanings"]:
            merged[key]["meanings"].append(e["meaning"])
    # 提示按条目下标回填到合并后的词条
    for idx, texts in hints.items():
        if idx >= len(entries):
            continue
        base = core_fix_head(entries[idx]["head"]).lower()
        if base not in merged:
            continue
        merged[base]["notes"].extend(texts)

    collections = []
    words = []
    number = 0
    for unit_no in sorted({merged[k]["unit"] for k in order}):
        keys = [k for k in order if merged[k]["unit"] == unit_no]
        cid = "core-%02d" % unit_no
        ctitle = "第 %d 单元" % unit_no
        collections.append({
            "id": cid,
            "title": ctitle,
            "sortOrder": len(collections),
            "wordCount": len(keys),
            "range": [number + 1, number + len(keys)],
        })
        for key in keys:
            item = merged[key]
            number += 1
            head = item["head"]
            meanings = item["meanings"]
            meaning = core_merge_meanings(meanings)
            if not meaning:
                meaning = CORE_MEANING_FALLBACK.get(key, "")
            if not meaning:
                raise SystemExit("核心词「第 %s」没有释义，且没有兜底" % head)
            word = {
                "id": number,
                "number": number,
                "word": head,
                "meaning": meaning,
                "category": core_category(meanings[0] if meanings else "", head),
                "collectionId": cid,
                "collectionTitle": ctitle,
            }
            if item["notes"]:
                word["hint"] = "；".join(item["notes"])
            words.append(word)

    if len(collections) != 2:
        raise SystemExit("核心词书应有 2 个单元，实际 %d" % len(collections))
    return collections, words


# ---------------------------------------------------------------------------
# 真题词频书源数据（docs/真题单词频率统计.json 等，由 25 省真题语料统计得到）
# ---------------------------------------------------------------------------
FREQ_WORD_UNIT = 200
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

# ---------------------------------------------------------------------------
# 词义辨析选项词频（docs/真题词义辨析选项词频.json，源自 docs/26真题词义辨析选项词频表.xlsx，
# 20 省 283 题 × 4 选项；由表格引擎导出，导出时已校验行数 / 排名连续 / 词频总和）
# ---------------------------------------------------------------------------
DISCRIM_SRC = os.path.join(ROOT, "docs", "真题词义辨析选项词频.json")
DISCRIM_ROWS = 948
DISCRIM_FREQ_SUM = 1132
# 源表畸形词条清洗：括号 / 方括号残留归一，笔误修正
DISCRIM_NORMALIZE = {
    "in](d.in) case of": "in case of",
    "instead of [": "instead of",
    "taking the lend": "taking the lead",  # 源表笔误：take the lead
}
# complete 的源表笔误，complete 本身已收录，直接跳过
DISCRIM_SKIP = {"comple"}
# 语言名等首字母大写词（词书按小写原形统计，专有形容词未收录）
DISCRIM_CAPITALIZE = {"chinese": "Chinese", "english": "English", "french": "French", "russian": "Russian"}
# 不规则变形 → 原形（差集比对与补充条目归并用）
DISCRIM_IRREGULAR = {
    "took": "take", "understood": "understand", "forgot": "forget", "got": "get",
    "grown": "grow", "kept": "keep", "made": "make", "told": "tell", "hidden": "hide",
    "lost": "lose", "spoken": "speak", "written": "write", "shook": "shake",
    "children": "child", "shelves": "shelf", "did": "do", "doing": "do",
    "given": "give", "broken": "break", "ran": "run", "died": "die",
    "held": "hold", "meant": "mean", "sent": "send", "spent": "spend",
    "built": "build", "felt": "feel", "fell": "fall", "driven": "drive",
    "crises": "crisis", "analyses": "analysis",
}
# 差集补充数量回归锚：源数据或归并规则变化时同步更新
DISCRIM_SUPPLEMENT_WORDS = 16
DISCRIM_SUPPLEMENT_PHRASES = 35

# ---------------------------------------------------------------------------
# 词频书编排：从难到易 + 删减小学初中课标常见词
# ---------------------------------------------------------------------------
SIMPLE_WORDS_SRC = os.path.join(ROOT, "docs", "义务教育课标常见词.json")
# 四档展示顺序（从难到易），词义辨析补充组由 append_discrimination_* 追加在最后
FREQ_BAND_ORDER = ["超纲词", "低频词", "中频词", "高频词"]
FREQ_BAND_KEYS = {"超纲词": "out", "低频词": "low", "中频词": "mid", "高频词": "high"}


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
    """解析 docs/真题单词频率统计.json → 四档 35 个单元（每 200 词一组）。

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


def _discrim_lemma_candidates(word):
    """变形 → 原形候选（不规则表 + 常见后缀规则），供差集比对。"""
    w = word.lower()
    cands = []
    if w in DISCRIM_IRREGULAR:
        cands.append(DISCRIM_IRREGULAR[w])
    if w.endswith("ies") and len(w) > 4:
        cands.append(w[:-3] + "y")
    if w.endswith("ier") and len(w) > 4:
        cands.append(w[:-3] + "y")
    if w.endswith("es") and len(w) > 3:
        cands.append(w[:-2])
    if w.endswith("s") and not w.endswith("ss") and len(w) > 2:
        cands.append(w[:-1])
    if w.endswith("ied") and len(w) > 4:
        cands.append(w[:-3] + "y")
    if w.endswith("ing") and len(w) > 3:
        cands += [w[:-3], w[:-3] + "e", w[:-4]]
    if w.endswith("est") and len(w) > 4:
        cands.append(w[:-3])
    if w.endswith("ed") and len(w) > 3:
        cands += [w[:-2], w[:-1], w[:-3]]
    if w.endswith("er") and len(w) > 3:
        cands.append(w[:-2])
    return [c for c in cands if c != w]


def _discrim_match_word(word, books):
    w = word.lower()
    if w in books:
        return w
    for c in _discrim_lemma_candidates(w):
        if c in books:
            return c
    return None


def parse_discrimination(json_path):
    """解析 docs/真题词义辨析选项词频.json（948 条 / 排名连续 / 词频总和 1132）。"""
    rows = read_json(json_path).get("rows", [])
    if len(rows) != DISCRIM_ROWS:
        raise SystemExit("词义辨析词条数应为 %d，实际 %d" % (DISCRIM_ROWS, len(rows)))
    ranks = [int(r["排名"]) for r in rows]
    if ranks != list(range(1, DISCRIM_ROWS + 1)):
        raise SystemExit("词义辨析排名不连续")
    if sum(int(r["词频(出现次数)"]) for r in rows) != DISCRIM_FREQ_SUM:
        raise SystemExit("词义辨析词频总和与源表不符（应 %d）" % DISCRIM_FREQ_SUM)
    return rows


def discrimination_entries(rows):
    """清洗 / 拆分 → [{kind, token, meaning, freq}]。

    分号合并行（源表同一格并了两个选项）拆成两条，释义按「、」顺序对应；
    对不上时整条释义给第一个词。"""
    entries = []
    for r in rows:
        raw = str(r["单词/短语"]).strip()
        meaning = tidy(str(r["最常考含义"]))
        freq = int(r["词频(出现次数)"])
        if raw in DISCRIM_SKIP:
            continue
        raw = DISCRIM_NORMALIZE.get(raw, raw)
        if ";" in raw:
            toks = [x.strip() for x in raw.split(";") if x.strip()]
            parts = [x for x in meaning.split("、") if x.strip()]
            ms = parts if len(parts) == len(toks) else [meaning] + [""] * (len(toks) - 1)
            for t, m in zip(toks, ms):
                entries.append({"kind": "phrase" if " " in t else "word",
                                "token": t, "meaning": m or meaning, "freq": freq})
        else:
            entries.append({"kind": "phrase" if " " in raw else "word",
                            "token": raw, "meaning": meaning, "freq": freq})
    return entries


def discrimination_supplement(entries, word_known, phrase_known):
    """与四本词书差集 → (missing_words, missing_phrases)。

    命中判定：精确形；原形归并（不规则表 + 常见后缀）；短语还看首词归并后的整条
    词组（gives up → give up）与单词书收录（according to 已在 4449 词书）。
    补充短语首词归并到原形（regarded as → regard as），保持短语书的原形词头风格。"""
    sup_w, sup_p = [], []
    for e in entries:
        tok = e["token"].lower()
        if e["kind"] == "word":
            base = DISCRIM_IRREGULAR.get(tok, tok)
            if _discrim_match_word(base, word_known) is None:
                sup_w.append({"word": DISCRIM_CAPITALIZE.get(base.lower(), base),
                              "meaning": e["meaning"], "freq": e["freq"]})
        else:
            parts = tok.split()
            firsts = [parts[0]] + [c for c in _discrim_lemma_candidates(parts[0]) if c != parts[0]]
            if tok in phrase_known or tok in word_known:
                continue
            if any(" ".join([f] + parts[1:]) in phrase_known for f in firsts):
                continue
            if parts[0] in word_known:
                head = parts[0]
            else:
                lem = [c for c in _discrim_lemma_candidates(parts[0]) if c in word_known]
                head = lem[0] if lem else parts[0]
            sup_p.append({"word": " ".join([head] + parts[1:]),
                          "meaning": e["meaning"], "freq": e["freq"]})

    def dedupe(items):
        seen, out = set(), []
        for it in items:
            key = it["word"].lower()
            if key in seen:
                continue
            seen.add(key)
            out.append(it)
        return out

    return dedupe(sup_w), dedupe(sup_p)


def append_discrimination_words(collections, words, sup):
    """补充单词追加成词频书尾部的「词义辨析补充」组（编号顺延，section 单列供首页路径）。"""
    if not sup:
        return
    first = len(words) + 1
    cid = "discrim-01"
    ctitle = "词义辨析补充 · 第 %d–%d 词" % (first, first + len(sup) - 1)
    collections.append({
        "id": cid,
        "title": ctitle,
        "section": "词义辨析补充",
        "sortOrder": len(collections),
        "wordCount": len(sup),
        "range": [first, first + len(sup) - 1],
    })
    number = first - 1
    for it in sup:
        number += 1
        meaning = tidy(it["meaning"])
        words.append({
            "id": number,
            "number": number,
            "word": it["word"],
            "meaning": meaning,
            "category": pos_category(meaning, POS_CATEGORY_FREQ),
            "collectionId": cid,
            "collectionTitle": ctitle,
            "section": "词义辨析补充",
            "freq": int(it["freq"]),
        })


def append_discrimination_phrases(collections, words, sup):
    """补充短语追加成短语书尾部的「词义辨析补充」组（编号顺延，分类同名）。"""
    if not sup:
        return
    first = len(words) + 1
    cid = "discrim-01"
    ctitle = "词义辨析补充 · 第 %d–%d 条" % (first, first + len(sup) - 1)
    collections.append({
        "id": cid,
        "title": ctitle,
        "sortOrder": len(collections),
        "wordCount": len(sup),
        "range": [first, first + len(sup) - 1],
    })
    number = first - 1
    for it in sup:
        number += 1
        words.append({
            "id": number,
            "number": number,
            "word": it["word"],
            "meaning": tidy(it["meaning"]),
            "category": "词义辨析补充",
            "collectionId": cid,
            "collectionTitle": ctitle,
            "freq": int(it["freq"]),
        })


def load_simple_words(json_path):
    """读取义务教育课标常见词表（docs/义务教育课标常见词.json）。"""
    words = read_json(json_path).get("words", [])
    if not words:
        raise SystemExit("义务教育课标常见词表为空：%s" % json_path)
    simple = {str(w).strip().lower() for w in words if str(w).strip()}
    if not simple:
        raise SystemExit("义务教育课标常见词表解析后为空")
    return simple


def rebuild_words_freq_easy_first(words, unit):
    """从难到易（超纲 → 低频 → 中频 → 高频）重排词频书、按 unit 重新切组并连续重编号。

    输入为删减简单词之后的四档词条；词义辨析补充组由 append_discrimination_words
    在其后追加。重编号意味着词频书的旧进度不再一一对应（用户已知并接受）。"""
    collections, ordered = [], []
    next_id = 1
    for band in FREQ_BAND_ORDER:
        band_words = sorted((w for w in words if w["section"] == band), key=lambda w: w["id"])
        for start in range(0, len(band_words), unit):
            chunk = band_words[start:start + unit]
            unit_no = start // unit + 1
            cid = "%s-%02d" % (FREQ_BAND_KEYS[band], unit_no)
            ctitle = "%s · 第 %d–%d 词" % (band, next_id, next_id + len(chunk) - 1)
            collections.append({
                "id": cid,
                "title": ctitle,
                "section": band,
                "sortOrder": len(collections),
                "wordCount": len(chunk),
                "range": [next_id, next_id + len(chunk) - 1],
            })
            for w in chunk:
                w["id"] = w["number"] = next_id
                w["collectionId"] = cid
                w["collectionTitle"] = ctitle
                ordered.append(w)
                next_id += 1
    return collections, ordered


def read_json(path):
    with io.open(path, encoding="utf-8") as f:
        return json.load(f)


def build(out_root):
    out_root = os.path.abspath(out_root)
    phrases_path = os.path.join(out_root, "books", "phrases-764.json")
    words_freq_path = os.path.join(out_root, "books", "words-freq.json")
    phrases_freq_path = os.path.join(out_root, "books", "phrases-freq.json")
    verbs_irregular_path = os.path.join(out_root, "books", "verbs-irregular.json")
    core_words_path = os.path.join(out_root, "books", "core-words.json")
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

    # 2) 你还在背单词吗（4449 词）已下架：不写盘、不进清单；
    #    只解析词表作为词义辨析差集的历史收录参照，保证两本词频书数据不因下架而变动
    _, words_4449 = parse_words_4449(MD_4449)

    # 3) 真题单词频率统计（6649 词 / 四档 35 个单元）
    collections_wf, words_wf = parse_words_freq(WORDS_FREQ_SRC)

    # 4) 真题短语频率统计（463 条 + 形近易混补充 26 条 = 489 条 / 14 个单元）
    collections_pf, words_pf = parse_phrases_freq(PHRASES_FREQ_SRC, PHRASES_CONFUSABLE_SRC)

    # 4.5) 词义辨析选项补充：清洗后与已收录词表差集，并入两本词频书尾部
    disc_rows = parse_discrimination(DISCRIM_SRC)
    disc_items = discrimination_entries(disc_rows)
    word_known = set(w["word"].strip().lower() for w in words_wf) | set(w["word"].strip().lower() for w in words_4449)
    phrase_known = set(w["word"].strip().lower() for w in words_pf) | set(w["word"].strip().lower() for w in words)
    sup_words, sup_phrases = discrimination_supplement(disc_items, word_known, phrase_known)
    if len(sup_words) != DISCRIM_SUPPLEMENT_WORDS or len(sup_phrases) != DISCRIM_SUPPLEMENT_PHRASES:
        raise SystemExit(
            "词义辨析补充数量异常：单词 %d（应 %d）/ 短语 %d（应 %d）"
            "——若为预期变更，请同步 DISCRIM_SUPPLEMENT_* 常量并在 README / progress 留痕"
            % (len(sup_words), DISCRIM_SUPPLEMENT_WORDS, len(sup_phrases), DISCRIM_SUPPLEMENT_PHRASES)
        )
    # 4.6) 词频书从难到易重排（超纲 → 低频 → 中频 → 高频），并删减课标常见的小学初中词后重新连续编号。
    # 过滤只作用于四档；词义辨析补充组（words-freq 尾部 + phrases-freq）是精挑内容，不参与删减。
    # 差集参照 word_known 已在过滤前用全量词表计算，避免被删的简单词被误补回。
    simple_words = load_simple_words(SIMPLE_WORDS_SRC)
    removed = [w for w in words_wf if w["section"] != "词义辨析补充"
               and w["word"].strip().lower() in simple_words]
    kept = [w for w in words_wf if w["section"] != "词义辨析补充"
            and w["word"].strip().lower() not in simple_words]
    collections_wf, words_wf = rebuild_words_freq_easy_first(kept, FREQ_WORD_UNIT)
    append_discrimination_words(collections_wf, words_wf, sup_words)
    append_discrimination_phrases(collections_pf, words_pf, sup_phrases)

    write_json(words_freq_path, {
        "catalogIdVersion": 2,
        "bookId": "words-freq",
        "source": os.path.basename(WORDS_FREQ_SRC),
        "collections": collections_wf,
        "words": words_wf,
    })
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

    # 6) 核心词（个人笔记 / 2 单元）
    collections_cw, words_cw = parse_core_words(CORE_WORDS_SRC)
    write_json(core_words_path, {
        "catalogIdVersion": 2,
        "bookId": "core-words",
        "source": os.path.basename(CORE_WORDS_SRC),
        "collections": collections_cw,
        "words": words_cw,
    })

    # 7) 词书清单（前端唯一入口，元信息由这里统一提供；3500 与 4449 词书已下架，不再列入）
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
                "id": "words-freq",
                "name": "真题单词频率统计",
                "shortName": "真题词频",
                "subtitle": "25 省真题 · 按频次四档",
                "description": "25 省历年真题统计的单词，按超纲 / 低频 / 中频 / 高频从难到易、每 200 词一组编排；已删减小学初中课标常见词，带真题频次与核心释义，尾部另补词义辨析选项高频词。",
                "dataUrl": "/data/books/words-freq.json",
                "wordCount": len(words_wf),
                "collectionCount": len(collections_wf),
                "hasSections": True,
                "spellingEnabled": True,
                "categoryLabel": "全部词性",
                "accent": "pink",
                "order": 2,
                "startFromFirst": True,
            },
            {
                "id": "phrases-freq",
                "name": "真题短语频率统计",
                "shortName": "短语词频",
                "subtitle": "25 省真题 · 按类按频次",
                "description": "25 省历年真题里的 463 条高频短语，按动词 / 介词连词 / 形容词 / 固定搭配四类、每 40 条一组编排；另补 26 条形近易混对照与词义辨析选项短语，带真题频次与用法提示。",
                "dataUrl": "/data/books/phrases-freq.json",
                "wordCount": len(words_pf),
                "collectionCount": len(collections_pf),
                "hasSections": False,
                "spellingEnabled": False,
                "categoryLabel": "全部分类",
                "accent": "gold",
                "order": 3,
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
                "order": 4,
                "startFromFirst": True,
                "verbFormsEnabled": True,
                "verbQuizEnabled": True,
            },
            {
                "id": "core-words",
                "name": "专升本英语 · 核心词",
                "shortName": "核心词",
                "subtitle": "手写笔记 · 两单元精读",
                "description": "按手写核心词笔记整理的两单元词表：每条给出中文释义与词性归类，笔记里的用法补充、词形派生与近义辨析作为提示随卡展示。",
                "dataUrl": "/data/books/core-words.json",
                "wordCount": len(words_cw),
                "collectionCount": len(collections_cw),
                "hasSections": False,
                "spellingEnabled": True,
                "categoryLabel": "全部分类",
                "accent": "pink",
                "order": 5,
                "startFromFirst": True,
            },
        ],
    }
    write_json(index_path, index)

    cats = {}
    for w in words:
        cats[w["category"]] = cats.get(w["category"], 0) + 1
    print("phrases: pages=%d words=%d categories=%s" % (len(collections), len(words), sorted(cats.items(), key=lambda kv: -kv[1])))
    cats_wf = {}
    for w in words_wf:
        cats_wf[w["category"]] = cats_wf.get(w["category"], 0) + 1
    print("words-freq: units=%d words=%d categories=%s" % (len(collections_wf), len(words_wf), sorted(cats_wf.items(), key=lambda kv: -kv[1])))
    cats_pf = {}
    for w in words_pf:
        cats_pf[w["category"]] = cats_pf.get(w["category"], 0) + 1
    print("phrases-freq: units=%d words=%d categories=%s" % (len(collections_pf), len(words_pf), sorted(cats_pf.items(), key=lambda kv: -kv[1])))
    print("discrimination: supplement words=%d phrases=%d" % (len(sup_words), len(sup_phrases)))
    print("words-freq simple-filter: removed=%d kept=%d units=%d" % (len(removed), len(words_wf), len(collections_wf)))
    cats_vi = {}
    for w in words_vi:
        cats_vi[w["category"]] = cats_vi.get(w["category"], 0) + 1
    print("verbs-irregular: groups=%d words=%d categories=%s" % (len(collections_vi), len(words_vi), sorted(cats_vi.items(), key=lambda kv: -kv[1])))
    cats_cw = {}
    for w in words_cw:
        cats_cw[w["category"]] = cats_cw.get(w["category"], 0) + 1
    print("core-words: units=%d words=%d categories=%s" % (len(collections_cw), len(words_cw), sorted(cats_cw.items(), key=lambda kv: -kv[1])))
    print("manifest: %s" % ", ".join("%s(%d)" % (b["id"], b["wordCount"]) for b in index["books"]))
    print("output: %s" % out_root)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "public", "data"))

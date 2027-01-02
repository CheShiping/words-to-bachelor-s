<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="词间日和 · Words in Bloom —— 专升本真题词书学习应用，线上地址 cheshiping.github.io/words-to-bachelor-s">
</p>

<p align="center">
  <b><a href="https://cheshiping.github.io/words-to-bachelor-s/">cheshiping.github.io/words-to-bachelor-s</a></b>
</p>

<p align="center">
  <a href="https://cheshiping.github.io/words-to-bachelor-s/"><img src="https://img.shields.io/badge/%E5%9C%A8%E7%BA%BF%E4%BD%93%E9%AA%8C-%E6%89%93%E5%BC%80%E5%8D%B3%E7%94%A8-b56f82?style=flat-square" alt="在线体验"></a>
  <img src="https://img.shields.io/badge/Next.js-15-b56f82?style=flat-square" alt="Next.js 15">
  <img src="https://img.shields.io/badge/React-19-b56f82?style=flat-square" alt="React 19">
  <img src="https://img.shields.io/badge/%E9%9D%99%E6%80%81%E5%AF%BC%E5%87%BA-out%2F-b56f82?style=flat-square" alt="静态导出到 out/">
  <img src="https://img.shields.io/badge/%E4%BA%94%E8%AF%8D%E4%B9%A6-7%2C988%20%E6%9D%A1-b56f82?style=flat-square" alt="五词书，共 7,988 条">
</p>

<p align="center">
  把《专升本真题核心词组》《真题单词频率统计》《真题短语频率统计》《不规则动词表》与《核心词笔记》做成一间可以一直待下去的网页书房。<br>
  打开先选词书，浏览器自动记住；无需登录，学习进度只写在你自己的浏览器里。
</p>

---

## 界面

<p align="center">
  <img src="./assets/readme/shot-home-light.webp" width="49%" alt="首页：学习概览、词库进度环与连续学习天数">
  <img src="./assets/readme/shot-library-light.webp" width="49%" alt="词典库：按词集、词性、状态筛选的单词卡片">
</p>
<p align="center">
  <img src="./assets/readme/shot-study-light.webp" width="49%" alt="沉浸学习（浅色）：大字单词、音标与释义">
  <img src="./assets/readme/shot-study-dark.webp" width="49%" alt="沉浸学习（暗色）：夜樱主题下的同一个单词卡片">
</p>

<p align="center"><sub>浅色「暖粉和风」与暗色「夜樱」，同一张卡片，两种光。</sub></p>

## 能做什么

- **五词书** —— 首次打开先选一本，浏览器自动记住；顶栏随时切换，每本书的进度、收藏与复习排期各自独立保留（原 3500 词书与 4449 词书已下架）。
- **词典库** —— 真题词组书 764 条 / 39 页；真题单词频率统计 5,750 词 / 32 组（按超纲 → 低频 → 中频 → 高频从难到易，已删减小学初中课标常见词）；真题短语频率统计 524 条 / 15 组（含 26 条形近易混与 35 条词义辨析补充）；不规则动词表 72 词 / 4 种变化型；核心词笔记 878 词 / 2 单元；支持按词集、词性 / 分类、状态筛选与搜索、排序、分页。
- **沉浸学习** —— 一次只面对一个词：大字与释义（词组书配英文例句与中文译文；词频书展示真题出现频次，短语词频书附用法提示，不规则动词书并列三态），配 `学习 / 待复习 / 已掌握` 三档状态。
- **记忆卡片** —— 点击翻面，左右滑动换卡；可单独按词集或状态抽卡，待复习的词可一键标为「已掌握」。
- **记忆测试** —— 看释义选单词、看单词选释义、拼写填空三种题型混合出题（词组书与短语词频书只出中英互测，不规则动词书另加「看过去式选原形 / 看过去分词选过去式」三态互测），答完给错题清单。
- **间隔复习** —— 答对累积、答错清零并重新排期，复习时间从 4 小时递增到 30 天。
- **移动端手势** —— 左右滑动切换单词、卡片乃至整个页面，底部导航常驻，触屏目标均不小于 44px。
- **明暗双主题** —— 夜樱模式默认跟随系统偏好，也可在顶栏手动切换并记住选择。
- **进度自持** —— 状态、收藏、连续天数、测试成绩全部存在 `localStorage`，无账号、无后端、不上传。

## 词库是怎么来的

<p align="center">
  <img src="./assets/readme/pipeline.svg" width="100%" alt="数据流：docs 下的词表 Markdown / 词频 JSON 经 build_books.py 解析清洗，生成五本词书与清单，再由 Next.js 静态导出到 out">
</p>

`scripts/build_books.py` 把 `docs/` 下的词表源数据解析成五本词书与一份清单，确定性可复现；`init.sh` 会重新生成后逐文件 diff 做幂等校验。

**专升本真题核心词组** 由 `parse_phrases()` 解析 `docs/专升本真题核心词组.md` 的 4 列表格：

- 按原书 **39 页**分节，764 条编号 1–764 逐条校验（列数、编号连续、例句必须是英文 + 中文两行）；
- 多义项的 `<br>` 合并成中文分号，避免把 HTML 带进界面；
- 从 `usage. / phrv. / idm. / collocation.` 等标签派生 7 类分类，供词典库筛选；
- 例句拆成 `exampleEn / exampleZh` 两个字段；Word 列里的 `(sb)`、`…` 原样保留，这是真题原形态。

**你还在背单词吗（已下架）** 原由 `parse_words_4449()` 解析 `docs/2027专升本英语你还在背单词吗.md` 的 3 列表格：

- 正文按每 **200 词一组**分节（共 23 组：22×200 + 末组 49），4449 条编号 1–4449 逐条校验；
  原书左栏 `Word` 与右栏 `Meaning` 按编号一一对应，附录 B 仍保留逐页原文备份；
- 多义项的 `<br>` 合并成中文分号；首条释义的词性标签派生 14 类分类，供词典库筛选；
- 原版无音标、无例句，故数据层不写 `phonetic` / `exampleEn`，界面自动隐藏对应区块；
- PDF 原文用 137 个康熙部首 / CJK 简化偏旁兼容字符，正文已用 NFKC + 22 个显式映射统一成规范汉字，
  用字对照见 `docs/` 附录 A，逐页原始文本见附录 B；
- 该词书已从词书清单下架：不再生成 `words-4449.json`，解析器保留归档，词表仅作为词义辨析差集的历史收录参照（不写盘），
  保证两本词频书的数据不因下架而变动。

**真题单词频率统计** 由 `parse_words_freq()` 解析 `docs/真题单词频率统计.json`（25 省历年真题语料统计）：

- 共 **6,649 词**：大纲内 4,140 词（高频 ≥50 次 1,200、中频 20–49 次 860、低频 1–19 次 2,080）+ 超纲 2,509 词；
- 四档按 **每 200 词一组**切分（高频 6 / 中频 5 / 低频 11 / 超纲 13），组内按真题频次从高到低；
- 编排顺序为 **超纲 → 低频 → 中频 → 高频（从难到易）**，首页推荐与学习默认从超纲词开始；
- 按 `docs/义务教育课标常见词.json`（保守口径的义务教育课标常见词，可人工增删）删减四档中的
  小学初中常见词 915 个，删减后重新连续编号；
- 全书连续编号 1–6,649，频次写入 `freq` 字段，页面以「真题 N 次」徽章展示；首条释义的词性标签派生 16 类分类；
- 释义中的换行义项合并成中文分号；四档分区写入 `section`，首页「长期学习路径」按四档显示进度；
- 尾部另补「词义辨析补充」组（见下），编号顺延至 6,650 起，首页路径多出第五档。

**真题短语频率统计** 由 `parse_phrases_freq()` 解析 `docs/真题短语频率统计.json` 与 `docs/真题短语形近易混.json`：

- 主表 **463 条**按四类分组（动词短语 268 / 介词与连词短语 108 / 形容词短语 54 / 固定搭配与句型 33），每 **40 条一组**共 13 组；
- 第五部分 37 组形近易混里未被主表收录的 **26 条**单独成「形近易混短语」补充组，去重后共 **489 条 / 14 组**；
- 频次写入 `freq`，用法提示写入可选 `hint`，在学习卡与记忆卡背面以「提示：」展示；
- 短语书不出拼写题；词频书支持拼写题；清单用 `startFromFirst` 标记让首页从第一组（高频词 / 动词短语）开始推荐。

**词义辨析选项补充** 由 `parse_discrimination()` + `discrimination_supplement()` 解析 `docs/真题词义辨析选项词频.json`
（转自 `docs/26真题词义辨析选项词频表.xlsx`，20 省 283 题 × 4 选项）：

- 源表 948 条（词频总和 1,132）逐条清洗：分号合并格拆成两条、括号 / 方括号残留归一、
  笔误修正（`taking the lend → taking the lead`）、`comple`（complete 的笔误）跳过；
- 与已收录词表做**差集**（词频书 + 已下架 4449 词书的历史词表参照）：精确形、原形归并（不规则表 + 常见后缀）、短语首词归并整条词组三层判定，
  已收录的 897 条不重复加入，避免同一词两份进度；
- 缺的 **16 个单词**（across、addictive、Chinese、crises→按原形归并等）并入词频单词书尾部「词义辨析补充」组，
  编号顺延 6,650–6,665；缺的 **35 条短语**（hand on、take part in、listen to、die down 等）并入短语书尾部，
  首词归并到原形（regarded as → regard as），编号顺延 490–524，分类「词义辨析补充」；
- 补充数量写进 `DISCRIM_SUPPLEMENT_*` 回归锚，源数据或归并规则变化时构建会显式报错提醒同步。

**不规则动词表** 由 `parse_irregular_verbs()` 解析 `docs/不规则动词表.md`（转自 `docs/不规则动词表（竖版）.docx`）的 5 列表格：

- 共 **72 词**，按变化型分 **4 组**：AAA 三态同形 10 / ABB 过去式=过去分词 31 / ABC 三态各不相同 28 / ABA 原形=过去分词 3；
- 每条除常规字段外写入 `past` / `pastParticiple` / `pattern`，解析时**逐条校验形态与所属变化型是否自洽**，不一致直接报错；
- 前端 `VerbForms` 组件把三态并列成三格对照（原形 / 过去式 / 过去分词，标注一般现在时、一般过去时、被动语态·完成时），
  接入词典库、沉浸学习、记忆卡背面与收藏夹；其余四本词书没有这两个字段 → 零影响；
- 测验另加「看过去式选原形」「看过去分词选过去式」两种三态互测题型，选项取同组其它动词的原形；
  题型按配额均衡分配，保证每组题里三态题必定出现，不会被中英互测挤掉；
- 源表 `bear`（忍）的过去分词写作 `born`，已修正为 `borne`（`born` 是 `be` 的过去分词），修正记录留在 `docs/不规则动词表.md` 附录 A。

**核心词笔记** 由 `parse_core_words()` 解析 `docs/核心词.txt`（手写笔记：分隔符混用、有补充说明与错拼）：

- 词头 + 释义按制表符 / 中文边界切分；补充说明行里成对的「英文 + 中文」提升为独立词条，其余并作上一条的 `hint` 随卡展示；
- 错拼显式修正表（如 `infulence → influence`、`responsiblity → responsibility`）、同词头多义合并（忽略词性前缀去重）、
  词性标记（`v. / adj.`）从词头挪进释义、同义并列词头（`corn,crop,grain`）拆成多条；
- 共 **878 词 / 2 单元**，分类含词性派生与「单词 / 词组」；笔记原文不做改写，仅修正确认的错拼。

原《2027 专升本零基础 3500 词》已从词书清单下架（不再构建 `catalog.json`），其源文件与解析器作为历史归档保留在
`docs/2027专升本零基础3500词汇.md` 和 `scripts/build_catalog.py`；原《2027 专升本英语 你还在背单词吗》（4449 词 / 23 组）
也已下架（不再生成 `words-4449.json`，源文件与 `parse_words_4449()` 保留归档）。老用户留在 `localStorage` 的
`words-3500` 与 `words-4449` 进度分桶不会被删除，但再次打开时会回到选书弹框重新选择当前上架的词书。

六份数据（五本词书 + 词书清单）都由 `npm run catalog` 确定性生成。前端只先取几 KB 的清单，再按用户选择拉取对应词书，加新词书无需改前端代码。

## 快速开始

```bash
npm install
npm run dev      # http://localhost:3000
```

构建与本地预览：

```bash
npm run build    # 静态产物输出到 out/
npm run start    # 用 npx serve 预览 out/
```

重新生成全部词书（需 Python 3）：

```bash
npm run catalog                      # = python scripts/build_books.py
node scripts/check_migration.mjs     # 改动进度存储后跑一次回归（6 组断言）
```

`scripts/build_books.py` 输出六份文件，生成结果确定性可复现：

```text
public/data/books/phrases-764.json      真题核心词组（764 条）
public/data/books/words-freq.json       真题单词频率统计（5,750 词 / 32 组）
public/data/books/phrases-freq.json     真题短语频率统计（524 条 / 15 组）
public/data/books/verbs-irregular.json  不规则动词表（72 词 / 4 种变化型）
public/data/books/core-words.json       核心词笔记（878 词 / 2 单元）
public/data/books/index.json            词书清单（元信息 + 能力开关 + dataUrl）
```

新增词书只需在这个脚本里加一个解析函数、一个 JSON 与一条清单记录，前端完全由清单驱动，无需改动。

## 部署

推送到 `main` 即自动发布 —— 工作流在 `.github/workflows/deploy.yml`：

1. 首次使用时，在仓库 **Settings → Pages → Source** 选择 **GitHub Actions**（只需设置一次）；
2. 之后每次推送 `main`，都会自动构建并发布到 <https://cheshiping.github.io/words-to-bachelor-s/>。

工作流会自动判定部署路径：项目页设置 `NEXT_PUBLIC_BASE_PATH=/<仓库名>`，用户页留空；并生成 `out/.nojekyll`，避免 Jekyll 吞掉 `_next/` 目录。

本地复现线上效果（注意子路径构建产物只能在子路径下访问）：

```powershell
$env:NEXT_PUBLIC_BASE_PATH = "/words-to-bachelor-s"
npm run build
```

## 项目结构

```text
app/                 页面与全局样式（App Router）
components/          BloomApp.jsx（应用主体）、userStorage.mjs（进度分桶与 v2→v3 迁移）
public/data/         books/（五本词书 JSON 与 index.json 清单）
docs/                五本词书的源数据（Markdown / JSON / TXT / XLSX 导出）+ 归档的 3500 / 4449 词表
scripts/             build_books.py（多词书管线）、check_migration.mjs、check_books_ui.mjs 等
assets/readme/       README 配图（SVG + WebP）
out/                 npm run build 的静态产物
```

## 技术栈

Next.js 15（`output: "export"` 静态导出） · React 19 · GSAP 页面编排与指针动效 · WAAPI 卡片切换 · 纯 CSS 设计系统（暖粉和风 + 液态玻璃 + 三层花瓣粒子） · 无后端、无数据库、无追踪。

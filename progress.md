# 会话进度日志

## 当前状态

**最后更新：** 2026-11-19
**当前功能：** 无进行中功能 —— feat-017「4449 词书改为每 200 词一组分节」已交付并验证

## 状态概览

### 已完成

- [x] 核心应用全部功能（feat-001 ~ feat-010）
- [x] Agent harness（feat-011）
- [x] 线上发布：https://cheshiping.github.io/words-to-bachelor-s/
- [x] 卡片切换链路收敛到 `useCardDeck`，横滚抖动问题已修复
- [x] **多词书架构 + 旧进度迁移（feat-012）**：进度按书分桶、v2→v3 无损迁移、清单驱动按需加载
- [x] **真题核心词组词书数据（feat-013）**：764 条 / 39 页 / 例句 / 标签分类，三文件幂等校验
- [x] **词书选择弹框与切换入口（feat-014）**：首访强制选择、localStorage 记忆、顶栏切换、各页适配
- [x] **记忆卡片待复习词一键掌握（feat-015）**：`review` 卡片底部「去沉浸学习」改为「✓ 标为已掌握」，
  点击写入 `mastered`（清复习排期、连对计数置 2）；`mastered` 卡片显示禁用完成态「✓ 已掌握」；
  按「待复习」筛选时卡片出池后索引自动收敛，队列清空显示空状态
- [x] **《你还在背单词吗》4449 词书接入（feat-016）**：PDF → Markdown（223 页 / 附录 A 用字对照 / 附录 B 原文备份），
  `parse_words_4449()` 生成 words-4449.json（词性派生 14 类、无音标例句），清单第三条 + init.sh 四文件校验；
  前端零改动，三书 61/61 CDP 断言通过
- [x] **4449 词书改为每 200 词一组分节（feat-017）**：正文按 23 组分节（22×200 + 49），
  解析器用独立 GROUP_RE_4449，附录 B 保留逐页原文；三书 61/61 断言通过，out/ 已重导出

### 进行中

-（空）

### 下一步

1. 新需求进来时：在 `feature_list.json` 追加条目，按「一次一个功能」推进
2. 可选清理：`scripts/_probe2.mjs`、`_swipe_diag.mjs`、`_swipe_verify2.mjs` 是历史滑动排查诊断脚本，确认无用后可删除（需用户确认）

## 阻塞 / 风险

- 本机 WorkBuddy 环境的 `safe-delete` 批量删除守卫会在 `npm run build` 清理 `.next` 时误伤（阈值 50/次）。
  验证命令需带额度前缀：`CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`。
  这是**环境约束，不是项目问题**，未写进仓库脚本；其它环境直接 `./init.sh` 即可。
- `FlashPage.markMastered` 目前按 `flash.status === "review"` 预判「新池减少 1 张」。
  若将来支持多状态并集筛选、或一次操作影响多张卡片，需改成通用的池长变化后索引归一化（`useEffect` clamp）。

## 已做出的决策

- **卡片切换统一走 `useCardDeck`**：沉浸学习与记忆卡片共用同一套滑动/切换
- **入场动画原地淡入零位移**：侧向滑入会撑大 `scrollWidth`，已禁用
- **dev 固定 8773 端口且单实例**：多个 Next dev server 共用 `.next` 会互相破坏 manifest
- **进度按书分桶，但组件层保持「当前书扁平视图」**：`userStorage.mjs` 在读写时做分桶/摊平转换，
  所有旧组件（按 `user.words[id]` 读写）零改动；写入前必须经 `serializeUser` 同步回书桶
- **v2 数据必须迁移而非重置**：这次是「同一应用加书」，不是换词库；旧进度整体挪进 `books["words-3500"]`
- **词书清单是唯一扩展点**：`public/data/books/index.json` 提供 id / 名称 / 词数 / dataUrl /
  `hasSections` / `spellingEnabled` / `categoryLabel` 等能力开关，前端全部按元数据显隐
- **词组形态保真**：`warn (sb) of sth`、`both… and…` 原样保留；例句只在学习卡与记忆卡展示，不进测验
- **词组书不出拼写题**：带占位符的词组不适合手打，只保留中英互测
- **选书弹框一律复用设计系统同类型组件**：书卡片 `.journal-card`、标签 `.badge / .badge.collection`、
  进度条 `.path-bar`、按钮 `.pill`。初版自造了 4px 纯色左边框与高饱和薄荷按钮，与文本块主题明显冲突，已全部去掉；
  两本卡片结构完全对称，只用设计系统既有的粉 / 金两色 badge 区分
- **状态按钮只替换待复习卡片**：需求原话是「待复习的单词…变成已掌握按钮」，
  故 `new` / `learning` 卡片仍保留「去沉浸学习」入口，`mastered` 卡片显示禁用完成态，避免误删原有跳转能力
- **写状态复用 `updateWordStatus`**：与沉浸学习页「已掌握」按钮完全同语义，首页统计、词库筛选、复习排期自动同步
- **新 CTA 复用 `.pill` + 柔和纯色**（`--pink-soft / --pink-light / --plum`），无渐变；暗色主题变量自动适配
- **状态变更不复制切卡逻辑**：仍只有 `useCardDeck` 一套动画与 busy 锁；标记掌握只是状态写入 + 索引夹取

## 本次会话修改的文件

- 修改：`components/BloomApp.jsx`（`FlashPage` 增加 `markMastered` 与三态按钮）、
  `app/globals.css`（`.flash-nav .pill.mastered-cta` 柔和纯色）
- 新增：`scripts/check_flash_mastered.mjs`（30 项 CDP 回归，自包含静态预览与 Chrome）
- 修改：`AGENTS.md`（不变式 + 验证命令）、`feature_list.json`、`progress.md`、`session-handoff.md`、`README.md`
- 生成：`out/` 重新静态导出；截图 `shots/flash-mastered/01~04`
- 未改：`public/data/` 三份词书数据、`components/userStorage.mjs`、`docs/` 两份词表 md

## 完成证据

- [x] `node scripts/check_flash_mastered.mjs`：真实 Chrome CDP 回归 **30/30 通过**
  （默认池待复习词显示新 CTA / 按待复习筛选 1/3 / 点击写 `mastered` + `reviewAt=null` + `correctStreak=2` /
  池 1/3→1/2→1/1→0/0 且自动落到下一张 / 队列清空无空白卡与残留按钮区 /
  已掌握态禁用 / 学习中态保留去沉浸学习 / 刷新持久化 / 首页统计 / 暗色无渐变 / 移动端不溢出 / 无 JS 异常）
- [x] `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`：完整门禁通过，三份词书数据一致，`out/index.html` 已重新导出
- [x] `npm run build`：静态导出成功（改动后、门禁前各跑一次）
- [x] 截图人工复核：`shots/flash-mastered/01-review-cta.png`（浅色新 CTA）、`02-after-click.png`、
  `03-mastered-and-learning.png`、`04-mobile.png`（暗色移动端完成态）
- [x] 历史证据：`node scripts/check_migration.mjs` 6/6、`node scripts/check_books_ui.mjs` 44/44、三文件 diff 幂等通过

## 给下一会话的备注

- 设计/交互硬约定都在 `AGENTS.md`「不变式」一节与 `.workbuddy/memory/MEMORY.md`，改动卡片相关代码前先读
- **改动进度存储前先跑 `node scripts/check_migration.mjs`**；改动词书数据后必须 `npm run catalog` 重建三份产物
- 改动记忆卡片状态按钮后跑 `node scripts/check_flash_mastered.mjs`（脚本会自动起静态预览，无需手工开服务）
- 改完源码要 `npm run build` 重新导出 `out/`，否则 8773 静态预览看到的仍是旧版本
- 本地预览：`python -m http.server 8773 --directory out`（与 Next dev 不要同时开）

## 文档产出（2026-11-12）

- 新增根目录 **`DESIGN_SYSTEM.md`**：归纳 `app/globals.css`（2,174 行 / 178 个类选择器）、
  `components/BloomApp.jsx`（WAAPI/GSAP 时序、手势阈值、花瓣参数）、`app/layout.jsx`（主题首帧）、
  以及 `AGENTS.md` / 项目记忆中的设计硬约定，共 13 节：定位 / 原则 / tokens / 玻璃材质 / 排版 /
  组件目录 / 状态色 / 动效三层 / 夜樱主题 / 响应式 / z-index / 无障碍 / 扩展约定与验证。
- 文档明确「渐变边界」：既有主 CTA、进度条、装饰渐变保留；**新增状态型 CTA 一律柔和纯色**，
  不自造高饱和色块或第二套按钮语言。
- 纯文档产出：未改动任何源码、样式、词书数据；`feature_list.json` 保持不变（功能唯一事实源，
  文档不占功能条目）。`out/` 由门禁重新导出，内容与基线一致。
- 验证：`CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh` 通过
  （三份词书数据一致、`npm run build` 成功、`out/index.html` 存在）。基线提交 `07b9b89`。

## feat-016 会话（2026-11-19）

### 目标
把用户提供的 `docs/2027专升本英语 你还在背单词吗.pdf`（223 页 / 4449 词）作为第三本词书接入，
复用已落地的清单驱动架构，前端零改动。

### PDF 分析与转换
- 按项目约定先把中文文件名复制到 ASCII 路径再交给 PDF CLI；`-f txt` + `-f structure` 双路交叉校验：
  txt 得 223 个页脚 / 446 个 `Word Meaning` 双栏表头，structure 得 223 sections / 446 tables，完全吻合。
- 版式：每页左栏「编号 + 英文单词」20 条（末页 9 条），右栏「编号 + 词性释义」；多义项分行。
- 校验结果：编号 1–4449 连续无缺；223 页 = 222×20 + 9；两栏按编号一一对应，0 异常页。
- 用字规范化：NFKC + 22 个 CJK 简化偏旁显式映射 + `戶→户`，共处理 137 个兼容字符；
  正文保留 `…`（599 处），附录 A 收录原字符/码位/规范字/出现次数，附录 B 保留 223 页逐页原文（字符未改动）。
- 生成 `docs/2027专升本英语你还在背单词吗.md`（737 KB / 21,486 行）：按页分节 3 列表格
  `# / Word / Meaning`，多义项用 `<br>` 分行，与词组书同构。

### 构建管线与数据
- `scripts/build_books.py`：新增 `MD_4449`、`POS_CATEGORY_4449`（15 个词性标签 → 14 类）、
  `parse_words_4449()`（复用 PAGE_RE / ROW_RE / APPENDIX_RE，校验 1–4449 连续 + 223 页），
  build() 第 3 步生成 words-4449.json，清单加第三条（hasSections=false / spellingEnabled=true / order=3）。
- `public/data/books/words-4449.json`：4449 词 / 223 页 / 14 类；每词含
  id/number/word/meaning/category/collectionId/collectionTitle；无音标、无例句。
- `catalog.json` 与 `phrases-764.json` 与改造前字节一致（git diff 为空）。
- `init.sh`：四文件幂等校验（`catalog.json` / `phrases-764.json` / `words-4449.json` / `index.json`），
  提示语同步为「四份词书数据一致」。

### 验证证据
- `node scripts/check_books_ui.mjs`：**61/61 通过**（原 44 项 + 新增 17 项）。
  新项覆盖：弹框三本 / 切第三本 / localStorage 记住 / 软重启回首页 / 词典库 223 页 4449 条 /
  分类「全部词性」含「名词」/ 释义无兼容字符与 `<br>` 字面量 / 沉浸学习分号合并释义且无音标例句 /
  学习写入独立书桶 / 记忆卡无例句 / 拼写题恢复 / 首页隐藏长期路径 / 进度隔离 / v2 迁移 / 暗色移动端 / 无 JS 异常。
  截图：`shots/book-picker/05b-4449-library.png`、`05c-4449-study.png`（另 `01-first-visit.png` 复核三书卡片风格）。
- `node scripts/check_migration.mjs`：6/6 通过（分桶逻辑未动，回归确认）。
- `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`：全门禁通过，四文件幂等 + build + out/ 重导出。
- 截图人工复核：第三本书卡沿用 `.journal-card` 玻璃底、`badge` pink-soft 徽章、`.path-bar`、`.pill` CTA，
  与第一本风格对称，无彩色左边框或高饱和块。

### 本次会话修改的文件
- 新增：`docs/2027专升本英语你还在背单词吗.md`、`public/data/books/words-4449.json`
- 修改：`scripts/build_books.py`、`scripts/check_books_ui.mjs`、`init.sh`、
  `public/data/books/index.json`、`feature_list.json`、`progress.md`、`README.md`、`AGENTS.md`、`session-handoff.md`
- 生成：`out/` 重新静态导出；截图 `shots/book-picker/05b、05c`
- 未改：`components/BloomApp.jsx`（清单驱动，前端零改动）、`components/userStorage.mjs`、
  `app/globals.css`、`catalog.json`、`phrases-764.json`

## feat-017 会话（2026-11-19）

### 目标
用户要求把 4449 词书的词集分节从每页 20 个改为每 200 个一组（先说 100，后改为 200）。

### 改动
- `docs/2027专升本英语你还在背单词吗.md`：正文按每 200 词一组重写为 23 组
  （22×200 + 末组 49，标题「第 N 组 · X–Y」），4449 条编号连续校验通过；
  附录 A（用字对照）不动，附录 B 仍保留原书 223 页逐页原文备份（字符未改动）。
- `scripts/build_books.py`：新增 `GROUP_RE_4449`（匹配「第 N 组」，与词组书 `PAGE_RE`「第 N 页」分开），
  `parse_words_4449()` 改按组解析、collection id 用 `group-NN`，并校验 23 组 + 每组词数 `[200]*22+[49]`；
  清单 description/subtitle 同步为「23 组 / 每 200 词」。
- `public/data/books/words-4449.json`：23 个 collection，`collectionCount` 经清单反映为 23。
- `scripts/check_books_ui.mjs`：断言由「223 页词集」改为「23 组词集」。
- 文档：README / AGENTS.md / session-handoff.md / feature_list.json / 项目记忆同步；前端零改动。

### 验证证据
- `npm run catalog`：words-4449 pages=23 words=4449；catalog.json 与 phrases-764.json git diff 为空。
- `node scripts/check_books_ui.mjs`：**61/61 通过**，词典库计数显示「共 23 组词集 · 筛选到 4449 个单词」，
  词卡徽章显示「第 1 组 · 1–200」；截图 `shots/book-picker/05b、05c` 人工复核通过。
- `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`：四文件幂等 + build + out/ 重导出全通过。

### 本次会话修改的文件
- 修改：`docs/2027专升本英语你还在背单词吗.md`、`scripts/build_books.py`、
  `scripts/check_books_ui.mjs`、`public/data/books/words-4449.json`、`public/data/books/index.json`、
  `feature_list.json`、`progress.md`、`README.md`、`AGENTS.md`、`session-handoff.md`、项目记忆
- 生成：`out/` 重新静态导出
- 未改：前端源码（BloomApp.jsx / userStorage.mjs / globals.css）、其余两本词书数据

## feat-018 / feat-019 会话（2026-12-27）

### 目标
- feat-018：把用户提供的《真题单词频率统计.pdf》《真题短语频率统计.pdf》接入系统，作为新词书背诵。
- feat-019：用户追加「3500 那本不要了」——从词书清单下架 3500 词书，旧进度分桶保留。

### 改动（feat-018）
- `docs/真题单词频率统计.json`（6,649 条）、`docs/真题短语频率统计.json`（463 条）、
  `docs/真题短语形近易混.json`（37 组 / 122 条）复制自 `English-practicing/词频统计/data/` 作为源数据。
- `scripts/build_books.py`：
  - 新增 `parse_words_freq()` → `books/words-freq.json`：高频 1,200 / 中频 860 / 低频 2,080 / 超纲 2,509
    四档、每 120 词一组共 57 组，编号 1–6,649，`freq` + `section` + 词性派生 16 类，释义换行合并为分号。
  - 新增 `parse_phrases_freq()` → `books/phrases-freq.json`：四类主表 463 条（每 40 条一组 13 组）+
    形近易混中未重复的 26 条补充组，共 489 条 / 14 组，`freq` + 可选 `hint`；校验 463/489/26 条与频次降序。
  - 清单追加两条：`words-freq`（hasSections=true、spellingEnabled=true、startFromFirst=true）、
    `phrases-freq`（hasSections=false、spellingEnabled=false、startFromFirst=true）。
- `components/BloomApp.jsx` / `app/globals.css`：
  - 可选 `freq` 在词卡、学习卡、记忆卡正面显示「真题 N 次」；可选 `hint` 在学习卡与记忆卡背面以
    `.example-block.hint-block` 显示「提示：…」（复用设计系统边框/底色 token）。
  - 首页「长期学习路径」分区由 `collections[].section` 动态派生（词频书四档）；`startFromFirst`
    让首页推荐取第一组（高频词 · 第 1–120 词 / 动词短语 · 第 1–40 条），主按钮文案改「从推荐词集开始」。
  - 选书弹框加宽至 980px、卡片 3 列（≤900px 2 列、≤700px 1 列），四本词书首屏即可看完。
- `scripts/check_books_ui.mjs`：扩为 102 项断言（频次徽章、提示块、四档路径、推荐第一组、
  形近易混 26 条筛选、短语书不出拼写题等）。

### 改动（feat-019）
- 清单移除 `words-3500`，`defaultBookId` 改 `phrases-764`，四本词书 order 重排为 1–4；
  `build_books.py` 不再构建 `catalog.json`（移除 `build_catalog` 依赖），删除 `public/data/catalog.json`。
- `FALLBACK_BOOKS` 换成已上架四本书的元数据；`init.sh` 幂等校验改为五份文件。
- `components/userStorage.mjs` 未改：v2→v3 仍把旧进度存进 `books["words-3500"]` 旧桶；
  已下架 `activeBookId=words-3500` 由 BloomApp 既有逻辑自动置空并回到首访选书弹框。
- 归档保留：`docs/2027专升本零基础3500词汇.md`、`scripts/build_catalog.py`（不再参与构建）。
- `scripts/check_flash_mastered.mjs` 测试夹具由 words-3500 改为 words-4449（30 项断言不变）。
- 文档：README / AGENTS.md / feature_list.json / session-handoff.md / assets/readme/*.svg 同步。

### 验证证据
- `npm run catalog`：`words-freq: units=57 words=6649`；`phrases-freq: units=14 words=489`（形近易混 26）；
  清单 manifest = phrases-764(764), words-4449(4449), words-freq(6649), phrases-freq(489)；
  `phrases-764.json`、`words-4449.json` 字节不变。
- `node scripts/check_books_ui.mjs`：**102/102 通过**（四书弹框首屏不滚动且无 3500 / 频次徽章 /
  提示块 / 四档学习路径 / 推荐第一组 / 形近易混筛选 26 / 短语书不出拼写题 / v2 迁移旧状态保留在
  words-3500 桶且回到选书框 / 暗色移动端 / 无 JS 异常）；截图 `shots/book-picker/01、05d~05h` 复核通过。
- `node scripts/check_migration.mjs`：6/6 通过；`node scripts/check_flash_mastered.mjs`：30/30 通过。
- `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`：五份词书数据一致 + build + out/ 重导出通过，
  `out/data` 已无 `catalog.json`。

### 本次会话修改的文件
- 新增：`docs/真题单词频率统计.json`、`docs/真题短语频率统计.json`、`docs/真题短语形近易混.json`、
  `public/data/books/words-freq.json`、`public/data/books/phrases-freq.json`
- 删除：`public/data/catalog.json`
- 修改：`scripts/build_books.py`、`scripts/check_books_ui.mjs`、`scripts/check_flash_mastered.mjs`、`init.sh`、
  `components/BloomApp.jsx`、`app/globals.css`、`public/data/books/index.json`、`assets/readme/hero.svg`、
  `assets/readme/pipeline.svg`、`feature_list.json`、`progress.md`、`session-handoff.md`、`README.md`、`AGENTS.md`
- 生成：`out/` 重新静态导出
- 未改：`components/userStorage.mjs`、`scripts/check_migration.mjs`、`docs/2027专升本零基础3500词汇.md`、`scripts/build_catalog.py`

---

## feat-020 · 《不规则动词表》词书接入 + 三态对照与三态互测（2026-12-30）

### 目标
把用户提供的 `docs/不规则动词表（竖版）.docx` 做成第五本词书，核心价值是三态对照（原形 / 过去式 / 过去分词）。
用户已确认方向：**三态对照面板 + 三态互测**（不只是把三态塞进释义字段），并确认 `bear` 的过去分词由 `born` 修正为 `borne`。

### 源数据
- `docs/不规则动词表（竖版）.docx`：竖版对照表，4 张表分别对应 AAA / ABB / ABC / ABA 四种变化型，
  共 72 条词条。表头用 `do / did / done` 示范三态并在「过去分词」列标注 `①被动语态 ②完成时`；
  `speak` 那一行原文混入了 `do 原型 / did 过去式 / done 过去分词` 的示范字样，解析时已清理。
- 转换产物 `docs/不规则动词表.md`：按变化型分 4 组（AAA 10 / ABB 31 / ABC 28 / ABA 3），编号 1–72 连续；
  附录 A 记录 `bear` 的修正（`born` → `borne`，理由：`born` 是 `be` 的过去分词），附录 B 保留原表逐表结构备份。

### 改动（feat-020）
- `scripts/build_books.py`：新增 `parse_irregular_verbs()`，解析 5 列表格（# / 中文 / 原形 / 过去式 / 过去分词），
  词条额外带 `past` / `pastParticiple` / `pattern`；**按变化型逐条校验形态一致性**
  （AAA 三态同形、ABB 过去式=过去分词≠原形、ABC 三态各不相同、ABA 原形=过去分词≠过去式），
  不一致直接报错。生成 `public/data/books/verbs-irregular.json`（4 组 / 72 词）。
- `public/data/books/index.json`：新增第五条 `verbs-irregular`，
  `categoryLabel="全部变化型"`、`verbFormsEnabled=true`、`verbQuizEnabled=true`、`order=5`。
- `components/BloomApp.jsx`：
  - `FALLBACK_BOOKS` 补第五条（清单加载失败时仍能用）。
  - 新增可复用 `VerbForms` 组件：原形 / 过去式 / 过去分词三格并列，标注用法场景
    （一般现在时 / 一般过去时 / 被动语态·完成时），同形项标「同原形」。
    接入**词典库词卡、沉浸学习卡、记忆卡背面、收藏夹词卡**；其余四本词书无 `past` 字段 → 零影响。
  - 测验新增两种题型：`past-to-base`（看过去式选原形）、`pp-to-past`（看过去分词选过去式）。
    选项取同组其它动词的**原形**，题干取形态值，避免形态值与原形混在一起产生歧义。
  - **题型按配额均衡分配**（`buildModePlan`）再打乱：原先逐题随机抽取会让整组题可能全是中英互测、
    三态题一道都没有；现在每种题型按比例必出现。
- `app/globals.css`：新增 `.verb-forms` / `.verb-form` 系列样式，视觉沿用既有 `.badge` 语义标签语言
  （柔和纯色底、无渐变、无高饱和色块）；紧凑模式（词典库 / 记忆卡）用金色小圆点代替「同原形」徽章，
  避免窄格里换行。书卡片描述加 `-webkit-line-clamp: 3` 并收紧 padding，让五本书仍能一屏看完。
- `init.sh`：幂等校验由五份扩到**六份**（含 `books/verbs-irregular.json`）。
- `scripts/check_books_ui.mjs`：断言由 102 项扩到 **124 项**，新增第五本书全链路断言
  （弹框首屏 / 三态面板 / 三态题实际出现 / 进度分桶独立 / 暗色移动端）。

### 验证证据
- `npm run catalog`：`verbs-irregular: groups=4 words=72 categories=[('ABB',31),('ABC',28),('AAA',10),('ABA',3)]`；
  前四本词书 JSON 字节不变。
- `node scripts/check_books_ui.mjs`：**124/124 通过**（五书弹框首屏无需滚动 / 每卡三格形态 /
  三态题实际出现且选项均为原形单词 / 进度分桶独立 / v2 迁移 / 暗色移动端 / 无 JS 异常）；
  截图 `shots/book-picker/01、05i–05k` 复核通过。
- `node scripts/check_migration.mjs`：6/6；`node scripts/check_flash_mastered.mjs`：30/30。
- `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`：六份词书数据一致 + build + out/ 重导出通过。

### 顺带修掉的两个真实问题
1. **回归脚本端口撞车**：上一次运行的 Chrome 子进程未完全退出，仍占着固定调试端口 9341；
   新一轮脚本连到旧实例（带着上一轮 localStorage），表现为 77/124 的大面积假失败。
   改为**按时间戳动态分配端口** + 退出时 `taskkill /T` 杀整个进程树。
2. **五本书放不进选书弹框首屏**：书卡片描述过长把卡片撑到 310–344px，弹框内容溢出 58px。
   描述限 3 行 + 收紧卡片 padding 后，`scrollHeight === clientHeight`，末卡底边 793 < 弹框底边 820。

### 本次会话修改的文件
- 新增：`docs/不规则动词表.md`、`public/data/books/verbs-irregular.json`
- 修改：`scripts/build_books.py`、`scripts/check_books_ui.mjs`、`init.sh`、`components/BloomApp.jsx`、
  `app/globals.css`、`public/data/books/index.json`、`feature_list.json`、`progress.md`、`AGENTS.md`、`README.md`
- 生成：`out/` 重新静态导出
- 未改：`components/userStorage.mjs`、`scripts/check_migration.mjs`、前四本词书 JSON

## feat-021 会话（2026-12-30）

### 目标
把用户手写笔记 `docs/核心词.txt` 整理为第六本词书。上一会话已完成代码与数据生成，
本会话接手收尾：补齐验证、修复未验证断言、登记 feature_list 并提交。

### 改动
- `docs/核心词.txt` 作为源数据入库（手写笔记：制表符 / 多空格混用分隔、成对补充说明、错拼、同义并列词头）。
- `scripts/build_books.py` 新增 `parse_core_words()`：
  词头 + 释义切分（制表符 / 中文边界）、补充说明行成对「英文 + 中文」提升为词条、其余并入上一条 `hint`、
  错拼修正表（CORE_HEAD_FIX / CORE_MEANING_FIX）、同词头多义合并（忽略词性前缀去重）、
  词性标记归入释义、同义并列词头拆分；生成 `public/data/books/core-words.json`（878 词 / 2 单元 / 7 类）。
- `public/data/books/index.json`：新增第六条 `core-words`（spellingEnabled=true、startFromFirst=true、order=6）。
- `components/BloomApp.jsx`：`FALLBACK_BOOKS` 补第六条。
- `init.sh`：幂等校验由六份扩到七份。
- `scripts/check_books_ui.mjs`：扩到 143 项断言（新增 5.9 核心词全链路）；修复上次会话未验证的两处断言——
  记忆卡正面本无 `.flip-meaning`（释义在背面，改为翻面后断言）、笔记提示只挂在带 hint 的词条上
  （41/878 条带提示，改为逐张后翻定位，首张在 id 8）；书卡计数断言 5→6（path-bar / journal-card 漏改）。
- `AGENTS.md` / `README.md` / `assets/readme/*.svg` 同步：七份数据、六本词书、13,301 条。

### 验证证据
- `npm run catalog`：`core-words: units=2 words=878 categories=[('名词',229),('单词',220),('词组',205),('动词',129),('形容词',81),('副词',11),('介词',3)]`；其余五本词书 JSON 字节不变。
- `node scripts/check_books_ui.mjs`：**143/143 通过**（六书弹框首屏无需滚动 / 核心词典库 2 组 878 条 /
  记忆卡背面释义与笔记提示 / 拼写题恢复 / 进度分桶独立 / v2 迁移 / 暗色移动端 / 无 JS 异常）。
- `node scripts/check_migration.mjs` 6/6；`node scripts/check_flash_mastered.mjs` 30/30。
- `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`：七份词书数据一致 + 构建通过，`out/` 已重新导出。

### 本次会话修改的文件
- 新增：`docs/核心词.txt`、`public/data/books/core-words.json`
- 修改：`scripts/build_books.py`、`scripts/check_books_ui.mjs`、`init.sh`、`components/BloomApp.jsx`、
  `public/data/books/index.json`、`feature_list.json`、`progress.md`、`AGENTS.md`、`README.md`、`assets/readme/hero.svg`、`assets/readme/pipeline.svg`
- 未改：`components/userStorage.mjs`、`scripts/check_migration.mjs`、前五本词书 JSON

## feat-022 会话（2026-12-30）

### 目标
用户提供 `docs/26真题词义辨析选项词频表.xlsx`（20 省 283 题 × 4 选项词频，948 条），要求扫描词频，
把「单词与短语」两本词频书里没有的内容补充进去。

### 数据提取
- 表格读取 / 校验走表格子代理（引擎只读，源表零修改）：948 行、排名 1–948 连续、词频总和 1132、最大 6 / 最小 1。
- 导出为 `docs/真题词义辨析选项词频.json`（title / columns / rows，引擎读 + 上下文转写，
  其中一行转写损坏「邻龙江」按第二份报告修复，修复后三重校验 + 行级结构 / 省份数一致性全部通过）。

### 改动
- `scripts/build_books.py`：
  - 新增词义辨析段：`parse_discrimination()`（948 / 排名连续 / 词频总和 1132 三重校验）、
    `discrimination_entries()`（清洗：分号合并格按「、」拆两条、`in](d.in) case of` / `instead of [` 归一、
    `taking the lend → taking the lead` 笔误修正、`comple`（complete 笔误）跳过）、
    `discrimination_supplement()`（与四本词书三层差集：精确形 → 原形归并（不规则表 + 常见后缀）→
    短语首词归并整条词组与单词书收录）、`append_discrimination_words / phrases`（尾部追加组）；
  - 写盘顺序调整：两本词频书 JSON 改在补充追加之后写盘；
  - `DISCRIM_SUPPLEMENT_WORDS=16 / PHRASES=35` 回归锚，数量漂移时构建显式报错；
  - 清单描述去掉硬编码总数，改述「尾部另补词义辨析选项高频词 / 短语」。
- `scripts/check_books_ui.mjs`：断言更新为六书 146 项（书卡 6665/58 与 524/15、五档学习路径、
  词集 / 分类下拉含「词义辨析补充」、清除筛选 524、头注释补词义辨析）。
- `AGENTS.md` / `README.md` / `assets/readme/*.svg` 同步：words-freq 6,665 词 / 58 组、phrases-freq 524 条 / 15 组、
  全站 13,352 条；README 词库是怎么来的新增「词义辨析选项补充」段。
- 另：接手收尾上一会话遗留的核心词书工作并单独提交（feat-021，`7f2c25b`）。

### 补充明细
- 单词 16 个（编号 6650–6665）：across / addictive / affirmative / animated / Chinese / English / French /
  impolitely / longan / novelty / reportedly / Russian / stimulation / stomachache / vaguely / worryingly；
- 短语 35 条（编号 490–524）：hand on、a matter、be made、be used、bring with、catch sight、come of、
  die down、die of、end up、find in、find up、fly into a rage、fly around、get ahead、get in touch、
  goji berry、hand up、hang around、keep away、keep track、kill time、listen to、make up to、make use、
  regard as、retire from、return in、run away、speak for itself、take part in、take the lead、
  talk about、talk back、work hard；
- 其余 897 条（含分号拆分后的词条）已被四本词书以精确形 / 原形 / 词组覆盖，不重复加入。

### 验证证据
- `npm run catalog`：`discrimination: supplement words=16 phrases=35`；words-freq 58 单元 / 6665 词、
  phrases-freq 15 单元 / 524 条；phrases-764 / words-4449 / verbs-irregular / core-words JSON 字节不变。
- `node scripts/check_books_ui.mjs`：**146/146 通过**（五档学习路径 / 频次徽章 / 词集与分类下拉 /
  形近易混 26 / v2 迁移 / 暗色移动端 / 无 JS 异常）；截图 05d 首页统计 6,665 词 / 58 组人工复核通过。
- `node scripts/check_migration.mjs` 6/6；`node scripts/check_flash_mastered.mjs` 30/30。
- `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`：七份词书数据一致 + 构建通过，`out/` 已重新导出。

### 本次会话修改的文件
- 新增：`docs/真题词义辨析选项词频.json`
- 修改：`scripts/build_books.py`、`scripts/check_books_ui.mjs`、`public/data/books/words-freq.json`、
  `public/data/books/phrases-freq.json`、`public/data/books/index.json`、`feature_list.json`、`progress.md`、
  `AGENTS.md`、`README.md`、`assets/readme/hero.svg`、`assets/readme/pipeline.svg`、`session-handoff.md`
- 未改：`components/BloomApp.jsx`、`components/userStorage.mjs`、phrases-764 / words-4449 / verbs-irregular / core-words JSON

## feat-023 会话（2026-12-31）

### 目标
用户要求：真题单词频率统计改为每 200 个一组（与 4449 词书的分组粒度对齐）。

### 改动
- `scripts/build_books.py`：`FREQ_WORD_UNIT` 120 → 200；四档由 57 组变为 **35 组**
  （高频 1200 词 → 6 组、中频 860 → 5 组、低频 2080 → 11 组、超纲 2509 → 13 组），
  加尾部「词义辨析补充」组共 **36 组**；清单描述「每 120 词一组」→「每 200 词一组」。
- 词条编号 1–6665、词义辨析补充组（6650–6665）不变，仅 collection 粒度变化；
  旧 collection id（high-01 等）含义随粒度变化（第 1 组从 120 词变 200 词），与 feat-017 同类影响。
- `scripts/check_books_ui.mjs`：断言同步（书卡 6665 条 / 36 个词集、推荐词集「高频词 · 第 1–200 词」、
  词集徽章、词典库 36 组 / 6665 条、段注释）。
- `README.md` / `AGENTS.md` / `session-handoff.md` 同步。

### 验证证据
- `npm run catalog`：words-freq units=36 words=6665；按 section 分布 高频 6 / 中频 5 / 低频 11 / 超纲 13 / 词义辨析补充 1；
  discrimination supplement words=16 phrases=35 不变；其余五本词书 JSON 字节不变。
- `node scripts/check_books_ui.mjs`：**146/146 通过**；`./init.sh` 七份数据幂等 + 构建通过，`out/` 已重新导出。

### 本次会话修改的文件
- 修改：`scripts/build_books.py`、`public/data/books/words-freq.json`、`public/data/books/index.json`、
  `scripts/check_books_ui.mjs`、`feature_list.json`、`progress.md`、`AGENTS.md`、`README.md`、`session-handoff.md`
- 未改：`components/BloomApp.jsx`、`components/userStorage.mjs`、其余五本词书 JSON

## feat-024 会话（2026-12-31）

### 目标
用户要求：词书《专升本英语 你还在背单词吗》（4449 词）也下架（继 3500 下架之后）。

### 改动
- `scripts/build_books.py`：不再生成 `words-4449.json`、清单移除 words-4449 条目（order 重排为 phrases-764 1 / words-freq 2 / phrases-freq 3 / verbs-irregular 4 / core-words 5）；
  `parse_words_4449()` 与 `docs/2027专升本英语你还在背单词吗.md` 保留归档，词表仍解析但不写盘，只作词义辨析差集的历史收录参照
  （若删掉参照，words-freq 会多出 33 个基础词并打乱 6650 起编号）；两本词频书数据字节不变。
- 删除 `public/data/books/words-4449.json`；`init.sh` 幂等校验由七份改为六份。
- `components/BloomApp.jsx`：`FALLBACK_BOOKS` 移除 words-4449、order 重排为五本，并同步 words-freq（6665/36）与 phrases-freq（524/15）兜底计数。
- `scripts/check_books_ui.mjs`：改五词书断言（弹框 5 本、首屏无需滚动、后续书索引前移），删除 4449 专属断言段、把第 5 节切书通用断言改到第 2 本词频书；
  新增「弹框不再出现 4449 词书」与 6.2「v3 里已下架 4449 的 activeBookId 自动清空、旧桶进度保留、其它词书进度不受影响、回到选书弹框」；共 135 项断言。
- `scripts/check_flash_mastered.mjs`：夹具由 words-4449 改为 words-freq（唯一 >3000 词的上架书），`cardNo()` 改为按 `#` 前缀取编号徽章（词频书正面还有「真题 N 次」的 `.badge.num`）。
- 文档 / 配图：README、AGENTS.md、session-handoff.md、hero.svg、pipeline.svg、项目记忆同步为五词书 8,903 条（764+6665+524+72+878）；4449 解析段标注已下架。

### 验证证据
- `npm run catalog`：manifest = phrases-764(764), words-freq(6665), phrases-freq(524), verbs-irregular(72), core-words(878)；
  words-4449.json 不再生成；discrimination supplement words=16 phrases=35 不变；其余五本词书 JSON 字节不变（words-freq 36 组为并行 feat-023）。
- `node scripts/check_books_ui.mjs`：**135/135 通过**（含 4449 下架 5 项新断言）。
- `node scripts/check_flash_mastered.mjs`：30/30；`node scripts/check_migration.mjs`：6/6。
- `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`：六份词书数据一致 + 构建通过，out/ 已重新导出。

### 本次会话修改的文件
- 删除：`public/data/books/words-4449.json`
- 修改：`scripts/build_books.py`、`init.sh`、`components/BloomApp.jsx`、`public/data/books/index.json`、
  `scripts/check_books_ui.mjs`、`scripts/check_flash_mastered.mjs`、`feature_list.json`、`progress.md`、
  `AGENTS.md`、`README.md`、`session-handoff.md`、`assets/readme/hero.svg`、`assets/readme/pipeline.svg`、`.workbuddy/memory/MEMORY.md`
- 未改：`components/userStorage.mjs`、`scripts/check_migration.mjs`、`docs/2027专升本英语你还在背单词吗.md`（归档保留）
- 并行会话 feat-023（词频书每 200 词一组）的改动保留在同一工作区并随本次提交一并入库

## feat-025 会话（2027-01-02）

### 目标
用户要求：真题单词频率统计按「超纲 → 低频 → 中频 → 高频」从难到易编排（先背难词），
并删减其中的小学词、初中词。经确认：删词依据由助手判断，词频书接受进度重置（重新连续编号）。

### 改动
- 新增 `docs/义务教育课标常见词.json`（1143 词，保守口径的小学 + 初中课标常见词，
  按课标话题域人工整理，宁漏勿误删；kept 高频词筛查后补入 read/study/learn/write/home 等 14 个漏收词）。
- `scripts/build_books.py`：
  - `load_simple_words()` 读取词表；`rebuild_words_freq_easy_first()` 把四档按
    超纲 → 低频 → 中频 → 高频重排、每 200 词重切词集并重新连续编号；
  - 过滤只作用于四档（词义辨析补充组保留）；差集参照 `word_known` 用**过滤前**全量词集
    （含 4449 参照），避免被删简单词被辨析补充误补回——supplement 锚定 16/35 不变；
  - manifest 描述改为「按超纲 / 低频 / 中频 / 高频从难到易…已删减小学初中课标常见词」。
- `scripts/check_books_ui.mjs`：words-freq 段断言全部更新（书卡 5750 条 / 32 组、五档路径新顺序、
  推荐词集「超纲词 · 第 1–200 词」、首词 percent、频次徽章 169 次、词典库 32 组 / 5750 条）。
- `AGENTS.md` / `README.md` / `session-handoff.md` / `assets/readme/*.svg` 同步（全站 7,988 条）。

### 补充说明
- 过滤 915 词（高频 567 / 中频 151 / 低频 144 / 超纲 39 + 其它 53），词频书剩 5,750 词；
  被删词占原词频总量的 51%（people / time / work / help / year 等超高频基础词）。
- 词表为保守口径：company / experience / develop / information 等阅读核心词**保留**；
  用户可自行往 `docs/义务教育课标常见词.json` 增删词后重跑 `npm run catalog`。
- 词频书重新编号 = 旧进度不再对应（用户已知并接受）；其余四本词书进度不受影响。

### 验证证据
- `npm run catalog`：simple-filter removed=915 kept=5750 units=32；补充锚定 16/35 不变；
  其余四本词书 JSON 字节不变。
- `node scripts/check_books_ui.mjs`：**135/135 通过**（五档路径新顺序 / 推荐超纲第一组 /
  首词 percent / 频次徽章 169 次 / 词典库 32 组 5750 条 / 下架 4449 断言 / v2 迁移 / 暗色移动端 / 无 JS 异常）。
- `node scripts/check_migration.mjs` 6/6；`node scripts/check_flash_mastered.mjs` 30/30
  （夹具 words-freq 按新编号注入仍有效）。
- `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`：六份词书数据一致 + 构建通过，`out/` 已重新导出。

### 本次会话修改的文件
- 新增：`docs/义务教育课标常见词.json`
- 修改：`scripts/build_books.py`、`public/data/books/words-freq.json`、`public/data/books/index.json`、
  `scripts/check_books_ui.mjs`、`feature_list.json`、`progress.md`、`AGENTS.md`、`README.md`、
  `session-handoff.md`、`assets/readme/hero.svg`、`assets/readme/pipeline.svg`
- 未改：`components/BloomApp.jsx`、`components/userStorage.mjs`、其余四本词书 JSON

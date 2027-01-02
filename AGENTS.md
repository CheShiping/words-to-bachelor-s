# AGENTS.md — 词间日和 (words-to-bachelor's)

纯静态 Next.js 15 + React 19 单词学习应用（专升本真题词书）。无后端、无数据库，
学习进度只存 localStorage。线上地址：https://cheshiping.github.io/words-to-bachelor-s/

## 启动工作流

开始写代码前，按顺序完成：

1. 完整阅读本文件与 `README.md`
2. 阅读 `feature_list.json` 与 `progress.md`，确定当前唯一功能
3. 运行 `./init.sh` 确认基线健康（失败先修验证，再开新功能范围）
4. 查看最近提交：`git log --oneline -5`

## 项目地图

- `components/BloomApp.jsx` —— 单文件应用主体（页面、状态、手势、词书加载与选书弹框都在这里）
- `components/userStorage.mjs` —— 进度存储纯逻辑：按词书分桶、v2→v3 迁移、序列化（无 React 依赖，可独立验证）
- `app/` —— App Router 页面外壳与全局 CSS（纯 CSS 设计系统：暖粉和风 + 夜樱）
- `public/data/books/phrases-764.json` —— 真题核心词组书（764 条 / 39 页）
- `public/data/books/words-freq.json` —— 真题单词频率统计（5750 词 / 超纲→低频→中频→高频 31 组 + 词义辨析补充组，从难到易、已删减课标常见小学初中词，含 `freq` / `section`）
- `public/data/books/phrases-freq.json` —— 真题短语频率统计（524 条 / 15 组 = 463 主表 + 26 形近易混 + 35 词义辨析补充，含 `freq` / `hint`）
- `public/data/books/verbs-irregular.json` —— 不规则动词表（72 词 / 4 种变化型，含 `past` / `pastParticiple` / `pattern`）
- `public/data/books/core-words.json` —— 核心词笔记（878 词 / 2 单元，含可选 `hint`）
- `public/data/books/index.json` —— **词书清单，加新词书的唯一扩展点**（元信息 + 能力开关 + dataUrl）
- `docs/不规则动词表.md` —— 不规则动词表源数据（4 组 72 词，附录 A 修正记录 + 附录 B 原表备份）
- `docs/核心词.txt` —— 核心词笔记源数据（手写笔记，由 parse_core_words 解析）
- `docs/真题单词频率统计.json` / `docs/真题短语频率统计.json` / `docs/真题短语形近易混.json` / `docs/真题词义辨析选项词频.json` —— 词频书与词义辨析补充的源数据（后者源自 `docs/26真题词义辨析选项词频表.xlsx`）
- `docs/义务教育课标常见词.json` —— 词频书删减小学初中词的过滤词表（保守口径，可人工增删后重跑 catalog）
- `scripts/build_books.py` —— 多词书统一构建管线（解析词组表 / 两份词频 JSON / 不规则动词表 / 核心词笔记 + 生成清单；4449 词表仅作词义辨析差集参照，不写盘）
- 已下架归档：`docs/2027专升本零基础3500词汇.md`、`scripts/build_catalog.py`（原 `public/data/catalog.json` 已删除）、`docs/2027专升本英语你还在背单词吗.md`（原 `public/data/books/words-4449.json` 已删除），均不再构建或列入清单
- `out/` —— `npm run build` 的静态导出产物（部署对象，不要手改）
- `shots/` —— 截图存档；`.workbuddy/memory/` —— 项目长期约定

## 不变式（违反会引入真实 bug）

- **卡片切换唯一入口**：`components/BloomApp.jsx` 的 `useCardDeck`（底层 `useSwipeDeck` + `switchCard`）。
  沉浸学习（`.study-card`）与记忆卡片（`.flip-card`）必须共用它，不要各自复制 move 逻辑。
- **`switchCard` 必须 `flushSync(commit)`** 同步提交，否则入场动画会挂到被卸载的旧元素，产生「空一帧 + 弹出」抖动。
- **入场动画必须原地淡入、零位移**，绝不能按方向从左/右滑入——会把 `scrollWidth` 撑出横向滚动条，
  且只在「下一个」方向出现，极易误判为方向性抖动。
- `html` 的 `overflow-x: clip` + `scrollbar-gutter: stable`、`.main` 的 `overflow-x: clip` 是上述问题的防线，勿删。
- 键盘方向键经 `moveRef` 复用同一 `move` 与同一把 busy 锁。
- **进度写入必须经 `serializeUser(user)`**：内存里的 `user` 是「当前书扁平视图」，直接 `JSON.stringify(user)`
  会把分桶结构写坏、丢掉其它词书的进度；`loadLocalUser` / `switchBookState` / `resetUser` 同理必须走 userStorage.mjs。
- **v2 → v3 迁移不可删**：老用户的 3,289 词进度靠它整体搬进 `books["words-3500"]`；3500 词书虽已下架，
  旧进度分桶必须保留，不能清空。已下架 `activeBookId` 由 BloomApp 自动置空并回到首访选书弹框。
- **3500 与 4449 词书已下架**：不要把 `words-3500` / `words-4449` 加回清单、`FALLBACK_BOOKS` 或选书弹框；`FALLBACK_BOOKS` 只放已上架五本书。
- **词书数据由 `index.json` 清单驱动**：新加词书 = `build_books.py` 里加一个解析器 + 一个 JSON + 一条清单记录；
  不要在 BloomApp 里硬编码书 id 列表（`FALLBACK_BOOKS` 只是清单加载失败时的兜底，不是事实源）。
- **词频 / 提示是可选字段**：`freq`（真题频次）与 `hint`（用法提示）只在存在时渲染，没有这两个字段的词书
  界面保持不变；词频书首页用清单的 `startFromFirst: true` 取第一组推荐（超纲词 / 动词短语），不要改回「最后一组」。
- **首页学习路径分区由 `collections[].section` 动态派生**：`hasSections: true` 的词书（当前仅真题词频书）显示五档路径
  （超纲 / 低频 / 中频 / 高频 / 词义辨析补充，从难到易），不要在前端硬编码分区名。
- **词义辨析补充挂在两本词频书尾部**：`discrim-01` 组（words-freq 第 6650–6665 词、phrases-freq 第 490–524 条），
  差集在构建期对已收录词表计算并经 `DISCRIM_SUPPLEMENT_*` 常量锚定数量——源数据或归并规则变化导致数量变化时
  构建会显式报错，不要静默吞掉，也不要把补充词条手写进其它书。参照集含已下架 4449 词表（`build()` 仍解析
  `docs/2027专升本英语你还在背单词吗.md` 但不写盘），不要为了「下架干净」把它从 `word_known` 删掉：
  否则 words-freq 会多出 33 个基础词（go / have / on / out…），6650 起的编号与已有进度会错位。
- **词频书删减简单词**：`load_simple_words()` 读 `docs/义务教育课标常见词.json` 过滤四档（词义辨析补充组不参与），
  过滤后 `rebuild_words_freq_easy_first()` 从难到易重排并**重新连续编号**——词频书旧进度不对应是已知代价；
  差集参照 `word_known` 必须用**过滤前**的全量词集，否则被删的简单词会被词义辨析补充误补回来。
- 首访 `needPick`（无 `activeBookId`）的选书弹框必须不可关闭：无关闭按钮、Esc 与遮罩点击都无效。
- 切书必须软重启：清空 quiz / lib / flash / quizSetup、回首页，否则旧书的筛选与题面会串到新书。
- 顶栏新增过书名胶囊，`.nav button em` 的 `white-space: nowrap` 与 `.nav` 的 `flex: 0 0 auto` 是防换行/溢出的防线，勿删。
- **新增面板必须复用设计系统同类型组件语言**：文本块用 `.journal-card`（玻璃底 + 内描边 + 26px 圆角）、
  标签用 `.badge` / `.badge.collection`、进度条用 `.path-bar`、按钮用 `.pill`。
  不要自造彩色左边框、高饱和色块或另一套按钮——与项目文本块主题冲突是真实缺陷，不是审美分歧。
- **记忆卡片的状态按钮不是「切卡」**：标为已掌握走 `updateWordStatus`，不要复制 `useCardDeck` 的动画/锁；
  按「待复习」筛选时该词会立刻出池，只需把 `flash.index` 夹进新池范围，否则末位会出现空白卡与越界计数。
- **三态能力是清单开关驱动的**：`verbFormsEnabled` 打开三态对照面板、`verbQuizEnabled` 打开三态互测题型。
  两者都由 `catalog.meta` 读取，**其它词书没有 `past` / `pastParticiple` 字段时 `VerbForms` 直接返回 null**，
  前端零影响——不要为了不规则动词书去改共享卡片的默认结构。
- **测验题型必须按配额均衡分配**（`buildModePlan`）：逐题随机抽取会让整组题可能全是同一种类型
  （连出 20 道中英互测、三态题一道都没有），这在真实使用里等于该题型没上线。

## 构建与预览

- 改完源码必须 `npm run build` 重新导出 `out/`，否则预览看到的仍是旧版本。
- dev server 固定 **8773 端口**，同一时间只保留一个 Next dev server（共用 `.next` 会互相破坏 manifest）。
- 部署：推送 `main` 自动发布（GitHub Actions → GitHub Pages，自动设置 `NEXT_PUBLIC_BASE_PATH`）。

## 工作规则

- **一次只做一个功能**：从 `feature_list.json` 中精确挑选一个未完成的功能
- **必须验证**：未运行验证命令前，不得声称完成
- **更新产物**：会话结束前更新 `progress.md` 与 `feature_list.json`
- **保持范围**：不修改与当前功能无关的文件
- **完成即推送（用户明确要求）**：每次功能做完、门禁通过后，直接 `git commit` 并 `git push origin main`，
  无需再询问用户是否推送。推送后 GitHub Actions 自动发布，不用手动部署、不用额外确认。
  只提交本次功能相关文件；仓库里既有的未跟踪文件（PDF、`DESIGN_SYSTEM.md`、历史诊断脚本等）保持原样，不顺手加入。
  提交信息用简洁的 `feat: / fix: / docs:` 前缀，不要带多余符号。

## 完成定义

功能只有满足以下全部条件才算完成：

- [ ] 目标行为已实现
- [ ] `./init.sh`（至少 `npm run build`）通过
- [ ] 证据已写入 `feature_list.json` 或 `progress.md`
- [ ] `out/` 已重新导出，仓库保持可重启状态
- [ ] 已 `git commit` 并 `git push origin main`（用户要求完成即推送，不需再问）

## 验证命令

```bash
./init.sh        # 完整验证：依赖 + 六份词书数据一致性 + 构建产物检查（推荐）
npm run build    # 最低门槛：静态导出必须成功
npm run catalog  # 改 docs/ 词表或 build_books.py 后，重建五本词书 + 清单
node scripts/check_migration.mjs  # 改动 components/userStorage.mjs 后必跑（6 组断言）
node scripts/check_books_ui.mjs   # 改动选书弹框/词书加载/频次展示/三态面板/核心词后跑（135 项 CDP 断言，需本机 Chrome + 8773 静态预览）
node scripts/check_flash_mastered.mjs  # 改动记忆卡片状态按钮后跑（30 项 CDP 断言，脚本自带静态预览）
```

> 本机 WorkBuddy 环境的 `safe-delete` 守卫会在 `next build` 清理 `.next` 时误伤，
> 验证时需用 `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh`。这是环境约束，勿写进仓库脚本。

## 范围边界

- 架构或风格决策不明 → 先查 `.workbuddy/memory/MEMORY.md` 与 README，仍不明则问用户
- 验证反复失败 → 更新 `progress.md`，标记需人工复核，不要硬闯
- `out/` 与 `shots/` 是生成物/存档，不作为修改对象
- 仓库应始终保持可重启状态：下一会话无需额外清理即可运行 `./init.sh`

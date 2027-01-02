# 会话交接

## 当前目标

- 目标：词间日和已上线（https://cheshiping.github.io/words-to-bachelor-s/），当前无进行中功能；新需求进来时先追加到 `feature_list.json`
- 当前状态：feat-001 ~ feat-025 全 done（核心功能 / 多词书 / 记忆卡片一键掌握 / 3500 与 4449 下架 / 两本真题词频书 / 不规则动词三态 / 核心词笔记 / 词义辨析补充 / 词频书 200 词一组 / 词频书从难到易并删减课标简单词）
- 当前上架五本词书：`phrases-764`（764）、`words-freq`（5750，超纲→低频→中频→高频 31 组 + 词义辨析补充组共 32 组，已删减课标简单词 915 个）、
  `phrases-freq`（524，含形近易混 26 + 词义辨析补充 35）、`verbs-irregular`（72）、`core-words`（878）；
  `words-3500` 与 `words-4449` 已下架（旧进度桶保留）
- 分支 / 提交：`main` 已推送 `origin/main`（feat-023/024/025），GitHub Actions 自动发布

## 近三次会话已完成

- [x] **feat-022（前一会话）：词义辨析选项词频补充进两本词频书**
  - 源表 `docs/26真题词义辨析选项词频表.xlsx`（948 条）→ `docs/真题词义辨析选项词频.json`（三重校验 + 行级结构校验）
  - `build_books.py` 新增词义辨析差集补充：清洗畸形词条 → 与已收录词表三层比对（精确形 / 原形归并 / 短语首词归并）→
    缺的 16 词并入 words-freq「词义辨析补充」组（6650–6665）、35 条短语并入 phrases-freq（490–524，新增同名分类）
  - `DISCRIM_SUPPLEMENT_*` 常量锚定补充数量，漂移即构建报错；写盘顺序调整为先追加后写 JSON
- [x] **feat-023（并行会话）：真题单词频率统计改为每 200 词一组**
  - `FREQ_WORD_UNIT` 120 → 200，四档由 57 组变为 35 组（高频 6 / 中频 5 / 低频 11 / 超纲 13）+ 补充组 = 36 组；
    词条编号 1–6665 与补充组不变，仅 collection 粒度变化
- [x] **feat-024（本次会话）：下架 4449 词书并保留旧进度**
  - `build_books.py` 不再生成 `words-4449.json`、清单移除 words-4449（order 重排 1–5）；`public/data/books/words-4449.json` 已删除；
    `parse_words_4449()` 与 `docs/2027专升本英语你还在背单词吗.md` 保留归档，词表仍解析但不写盘，仅作词义辨析差集参照
  - `FALLBACK_BOOKS` 只保留五本上架书（并同步 words-freq 6665/36、phrases-freq 524/15 兜底计数）
  - `init.sh` 幂等校验改为六份；`check_books_ui.mjs` 改五词书 135 项断言 + 4449 下架断言；
    `check_flash_mastered.mjs` 夹具换 `words-freq`（`cardNo` 按 `#` 前缀取编号徽章）

## 验证证据（feat-024 收尾时点）

| 检查项 | 命令 | 结果 |
|---|---|---|
| 词书重建 | `npm run catalog` | manifest = phrases-764(764) / words-freq(5750) / phrases-freq(524) / verbs-irregular(72) / core-words(878)；supplement words=16 phrases=35；simple-filter removed=915；words-4449.json 不再生成 |
| 浏览器回归 | `node scripts/check_books_ui.mjs` | **135/135 通过**（五书弹框首屏 / 不出现 3500 与 4449 / 已下架 4449 自动清空 activeBookId 且旧桶进度保留 / 其它词书进度不受影响 / 无 JS 异常） |
| 完整门禁 | `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh` | 六份词书数据一致 + build + `out/` 重导出通过 |
| 存储回归 | `node scripts/check_migration.mjs` | 6/6 通过 |
| 记忆卡片回归 | `node scripts/check_flash_mastered.mjs` | 30/30 通过（夹具 words-freq） |

## 文件变更（feat-023 + feat-024 两次提交合计）

- 删除：`public/data/books/words-4449.json`
- 修改：`scripts/build_books.py`、`init.sh`、`components/BloomApp.jsx`（FALLBACK_BOOKS 五本）、
  `public/data/books/index.json`、`public/data/books/words-freq.json`、`scripts/check_books_ui.mjs`、`scripts/check_flash_mastered.mjs`、
  `feature_list.json`、`progress.md`、`AGENTS.md`、`README.md`、`assets/readme/hero.svg`、`assets/readme/pipeline.svg`、`session-handoff.md`
- 未跟踪保持原样：`docs/26真题词义辨析选项词频表.xlsx`、`docs/不规则动词表（竖版）.docx`、PDF、`DESIGN_SYSTEM.md`、`scripts/_*` 诊断脚本等
- 未改：`components/userStorage.mjs`、`scripts/check_migration.mjs`、`docs/2027专升本英语你还在背单词吗.md`（归档保留）

## 已做出的决策

- 词义辨析 948 条与已收录词表做差集后**只补缺的 51 条**（16 词 + 35 短语），已收录的 897 条不重复加入，避免同一词两份进度
- **4449 下架后其词表仍作为差集参照**（只解析不写盘）：若从 `word_known` 去掉，words-freq 会多出 33 个基础词
  （go / have / on / out…）并打乱 6650 起的编号与已有进度，因此保持两本词频书数据不变
- 已下架词书的 `localStorage` 旧进度桶保留（3500 与 4449 均如此），`activeBookId` 指向已下架书时由 BloomApp 自动置空并回到选书弹框
- 补充挂在两本词频书**尾部**（编号顺延、section / 分类同名「词义辨析补充」），不动四档原书编号与编排
- 畸形词条清洗规则显式化（NORMALIZE / SKIP / CAPITALIZE / IRREGULAR 常量），补充数量用常量锚定，漂移即报错
- 补充短语首词归并到原形（regarded as → regard as），保持短语书原形词头风格；语言名首字母大写（Chinese 等）

## 阻塞 / 风险

- 无项目性阻塞。本机 `safe-delete` 守卫影响 `npm run build`（用 `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000`）；
  `git push` 失败参考 openssl + 7897 代理命令（见 `.workbuddy/memory/MEMORY.md`）
- `words-freq.json` 约 1.6 MB、按需拉取，首屏仍只取几 KB 清单，无性能风险
- 词义辨析源表如后续更新（xlsx 重导出），补充数量可能变化——构建会显式报错提醒同步 `DISCRIM_SUPPLEMENT_*` 与文档

## 下一会话启动

1. 阅读 `AGENTS.md`。
2. 阅读 `feature_list.json` 与 `progress.md`。
3. 查看本交接文档。
4. 在编辑前运行 `./init.sh`（本机带额度前缀）。

## 下一步建议

- 观察线上对词义辨析补充组的使用反馈（是否需要把补充组提到书前、或按频次混入四档）
- 如需恢复 3500 / 4449 词书或调整补充清洗规则，先追加到 `feature_list.json` 再动手

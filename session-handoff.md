# 会话交接

## 当前目标

- 目标：词间日和已上线（https://cheshiping.github.io/words-to-bachelor-s/），当前无进行中功能；新需求进来时先追加到 `feature_list.json`
- 当前状态：feat-001 ~ feat-022 全 done（核心功能 / 多词书 / 记忆卡片一键掌握 / 3500 下架 / 两本真题词频书 / 不规则动词三态 / 核心词笔记 / 词义辨析补充）
- 当前上架六本词书：`phrases-764`（764）、`words-4449`（4449）、`words-freq`（6665，含词义辨析补充 16 词）、
  `phrases-freq`（524，含形近易混 26 + 词义辨析补充 35）、`verbs-irregular`（72）、`core-words`（878）；`words-3500` 已下架
- 分支 / 提交：`main` 已推送 `origin/main`（feat-021 = `7f2c25b`，feat-022 为本次提交），GitHub Actions 自动发布

## 近三次会话已完成

- [x] **feat-020（前一会话）：《不规则动词表》词书 + 三态对照与三态互测**
  - `docs/不规则动词表.md`（72 词 / AAA·ABB·ABC·ABA 四型）→ `verbs-irregular.json`；前端 `VerbForms` 三态面板 + 两种三态互测题型（按配额均衡分配）
- [x] **feat-021（本会话收尾）：《核心词笔记》词书接入**
  - 上一会话已完成代码与数据（`parse_core_words()` 解析手写笔记 `docs/核心词.txt` → `core-words.json` 878 词 / 2 单元），
    本会话补齐验证与登记：修复两处未验证断言（记忆卡正面本无 `.flip-meaning`；笔记提示 41/878 条带 hint，改为逐张后翻定位）、
    书卡计数断言 5→6 漏改；`init.sh` 七份幂等；143/143 通过后单独提交
- [x] **feat-022（本会话）：词义辨析选项词频补充进两本词频书**
  - 源表 `docs/26真题词义辨析选项词频表.xlsx`（948 条）→ `docs/真题词义辨析选项词频.json`（三重校验 + 行级结构校验）
  - `build_books.py` 新增词义辨析差集补充：清洗畸形词条 → 与四本词书三层比对（精确形 / 原形归并 / 短语首词归并）→
    缺的 16 词并入 words-freq「词义辨析补充」组（6650–6665）、35 条短语并入 phrases-freq（490–524，新增同名分类）
  - `DISCRIM_SUPPLEMENT_*` 常量锚定补充数量，漂移即构建报错；写盘顺序调整为先追加后写 JSON

## 验证证据（feat-022 收尾时点）

| 检查项 | 命令 | 结果 |
|---|---|---|
| 词书重建 | `npm run catalog` | words-freq 58 单元 / 6665 词；phrases-freq 15 单元 / 524 条；supplement words=16 phrases=35；其余四本词书 JSON 字节不变 |
| 浏览器回归 | `node scripts/check_books_ui.mjs` | **146/146 通过**（六书弹框 / 书卡 6665·58 与 524·15 / 五档学习路径 / 词集与分类下拉含词义辨析补充 / 形近易混 26 / v2 迁移 / 暗色移动端 / 无 JS 异常） |
| 完整门禁 | `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh` | 七份词书数据一致 + build + `out/` 重导出通过 |
| 存储回归 | `node scripts/check_migration.mjs` | 6/6 通过 |
| 记忆卡片回归 | `node scripts/check_flash_mastered.mjs` | 30/30 通过 |

## 文件变更（feat-021 + feat-022 两次提交合计）

- 新增：`docs/核心词.txt`、`public/data/books/core-words.json`、`docs/真题词义辨析选项词频.json`
- 修改：`scripts/build_books.py`、`scripts/check_books_ui.mjs`、`init.sh`、`components/BloomApp.jsx`（feat-021 兜底第六条）、
  `public/data/books/index.json`、`feature_list.json`、`progress.md`、`AGENTS.md`、`README.md`、`assets/readme/hero.svg`、`assets/readme/pipeline.svg`、`session-handoff.md`
- 未跟踪保持原样：`docs/26真题词义辨析选项词频表.xlsx`、`docs/不规则动词表（竖版）.docx`、PDF、`DESIGN_SYSTEM.md`、`scripts/_*` 诊断脚本等
- 未改：`components/userStorage.mjs`、`scripts/check_migration.mjs`、phrases-764 / words-4449 / verbs-irregular / core-words JSON

## 已做出的决策

- 词义辨析 948 条与四本词书做差集后**只补缺的 51 条**（16 词 + 35 短语），已收录的 897 条不重复加入，避免同一词两份进度
- 补充挂在两本词频书**尾部**（编号顺延、section / 分类同名「词义辨析补充」），不动四档原书编号与编排
- 畸形词条清洗规则显式化（NORMALIZE / SKIP / CAPITALIZE / IRREGULAR 常量），补充数量用常量锚定，漂移即报错
- 补充短语首词归并到原形（regarded as → regard as），保持短语书原形词头风格；语言名首字母大写（Chinese 等）
- 核心词笔记的补充说明：成对「英文 + 中文」提升为词条，其余并作 hint 随卡展示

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
- 如需恢复 3500 词书或调整补充清洗规则，先追加到 `feature_list.json` 再动手

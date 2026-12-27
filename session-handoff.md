# 会话交接

## 当前目标

- 目标：词间日和已上线（https://cheshiping.github.io/words-to-bachelor-s/），当前无进行中功能；新需求进来时先追加到 `feature_list.json`
- 当前状态：核心功能 + 多词书 + 记忆卡片一键掌握 + 4449 每 200 词分组 + 两本真题词频书 + 3500 下架全部完成（feat-001 ~ feat-019 全 done）
- 当前上架四本词书：`phrases-764`（真题词组 764）、`words-4449`（4449 词）、`words-freq`（真题词频 6649）、`phrases-freq`（短语词频 489）；`words-3500` 已下架
- 分支 / 提交：`main` 已推送 `origin/main`，GitHub Actions 自动发布；本次 feat-018 / feat-019 合并一次提交

## 本次会话已完成

- [x] **feat-018：接入《真题单词频率统计》《真题短语频率统计》两本词书**
  - 源数据：`docs/真题单词频率统计.json`（6,649 条）、`docs/真题短语频率统计.json`（463 条）、`docs/真题短语形近易混.json`（37 组 / 122 条）
  - `scripts/build_books.py` 新增 `parse_words_freq()` → `public/data/books/words-freq.json`（4 档 57 组 / 6649 词 / `freq` + `section`）
  - 新增 `parse_phrases_freq()` → `public/data/books/phrases-freq.json`（463 条主表 + 形近易混补充 26 条 = 489 条 / 14 组 / `freq` + `hint`）
  - 清单加两条：`words-freq`（hasSections=true、spellingEnabled=true、startFromFirst=true）、`phrases-freq`（hasSections=false、spellingEnabled=false、startFromFirst=true）
  - 前端：可选 `freq` 徽章（词卡 / 学习卡 / 记忆卡正面）、可选 `hint` 提示块（学习卡 / 记忆卡背面，复用 `.example-block` token）；
    首页学习路径按 `collections[].section` 动态派生；`startFromFirst` 让首页推荐第一组（高频词 / 动词短语）；选书弹框 980px 3 列
- [x] **feat-019：下架 3500 词书**
  - 清单移除 `words-3500`，`defaultBookId` 改 `phrases-764`，其余四本 order 重排 1–4；
    `build_books.py` 不再构建 `catalog.json`，删除 `public/data/catalog.json`；`FALLBACK_BOOKS` 只保留四本已上架词书
  - `userStorage.mjs` 不动：v2→v3 迁移仍把旧进度保留在 `books["words-3500"]` 旧桶；已下架的 `activeBookId` 由 BloomApp 自动置空并回首访选书弹框
  - `init.sh` 幂等校验改为 5 份（四本词书 + 清单）；`check_flash_mastered.mjs` 夹具改用 `words-4449`
- [x] 文档 / README 配图 / AGENTS / feature_list / progress / 交接同步

## 验证证据

| 检查项 | 命令 | 结果 |
|---|---|---|
| 词书重建 | `npm run catalog` | words-freq 57 单元 / 6649 词 / 16 类；phrases-freq 14 单元 / 489 条（26 补充）；manifest 四本；既有 phrases-764 / words-4449 字节不变 |
| 浏览器回归 | `node scripts/check_books_ui.mjs` | **102/102 通过**（四书弹框首屏不滚动且无 3500 / 频次徽章 / 提示块 / 四档路径 / 推荐第一组 / 形近易混 26 / 短语书不出拼写题 / v2 迁移旧桶保留并回选书框 / 暗色移动端 / 无 JS 异常） |
| 完整门禁 | `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000 ./init.sh` | 五份词书数据一致 + build + `out/` 重导出通过；`out/data` 无 `catalog.json` |
| 存储回归 | `node scripts/check_migration.mjs` | 6/6 通过（v2 迁移 / 分桶 / 序列化 / 重置） |
| 记忆卡片回归 | `node scripts/check_flash_mastered.mjs` | 30/30 通过（夹具改为 words-4449） |
| 视觉复核 | `shots/book-picker/01、05d~05h、06、07` | 四书弹框 3 列、频次徽章与提示块样式与设计系统一致 |

## 文件变更

- 新增：`docs/真题单词频率统计.json`、`docs/真题短语频率统计.json`、`docs/真题短语形近易混.json`、
  `public/data/books/words-freq.json`、`public/data/books/phrases-freq.json`
- 删除：`public/data/catalog.json`
- 修改：`scripts/build_books.py`、`scripts/check_books_ui.mjs`、`scripts/check_flash_mastered.mjs`、`init.sh`、
  `components/BloomApp.jsx`、`app/globals.css`、`public/data/books/index.json`、`assets/readme/hero.svg`、
  `assets/readme/pipeline.svg`、`feature_list.json`、`progress.md`、`session-handoff.md`、`README.md`、`AGENTS.md`
- 生成：`out/` 重新导出；截图 `shots/book-picker/`（已忽略）
- 未改：`components/userStorage.mjs`、`scripts/check_migration.mjs`、`docs/2027专升本零基础3500词汇.md`、`scripts/build_catalog.py`（后两者归档保留）

## 已做出的决策

- 两份 PDF 各作为一本词书接入；词频是核心信息，`freq` 作为可选字段展示「真题 N 次」，不影响无该字段的三本词书
- 短语频次书主表 463 条 + 形近易混中未重复的 26 条 = 489 条（去重，避免同一短语两份进度）；100% 覆盖 PDF 第五部分内容
- 3500 词书「下架」= 从清单 / 兜底 / 构建产物移除；旧进度分桶保留、不迁移到其它书（id 语义不同），旧用户回首访选书弹框
- 首页学习路径分区动态取自 `collections[].section`；`startFromFirst` 让词频书推荐第一组而不是最后一组
- 选书弹框 3 列布局（980px 宽）保证四本书首屏可见，不新增配色；提示块复用 `.example-block` 边框 / 底色 token

## 阻塞 / 风险

- 无项目性阻塞。本机环境 `safe-delete` 守卫影响 `npm run build`（用 `CODEBUDDY_SAFE_DELETE_BULK_THRESHOLD=2000`）；
  `git push` 若失败参考 `.workbuddy/memory/MEMORY.md` 的 openssl + 7897 代理命令
- `words-freq.json` 1.56 MB，按需拉取（仅选中时请求），首屏仍只取几 KB 清单，无性能风险
- 无音标字段（两本词频书与 4449 / 词组书一样原版无音标），界面自动隐藏音标区
- 若将来恢复 3500：`docs/2027专升本零基础3500词汇.md` 与 `scripts/build_catalog.py` 仍在，可重新生成 `catalog.json` 并加回清单

## 下一会话启动

1. 阅读 `AGENTS.md`。
2. 阅读 `feature_list.json` 与 `progress.md`。
3. 查看本交接文档。
4. 在编辑前运行 `./init.sh`（本机带额度前缀）。

## 下一步建议

- 观察线上发布后对频次书 / 短语词频书的使用反馈（频次排序、超纲词档是否保留、形近易混补充是否展示充分）
- 如需恢复 3500 词书，或希望把词频书拆成「大纲词 / 超纲词」两本，先追加到 `feature_list.json` 再动手

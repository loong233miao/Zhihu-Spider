# 知页 · ZhihuTextKit

把知乎文章和回答整理成可搜索的本地文库。支持多作者、指定问题和关键词检索。只保存可读取的文字、署名、时间和原文链接，不配图，不做摘要，不接入大模型。

**先试读，再决定要采什么。** 解压后双击 `start.cmd`，输入 `3`。打开终端打印的 `reader.html`，用三条虚构内容体验全文检索与阅读。不需要登录、联网或安装第三方 Python 包。示例库和个人文库互相独立。

## 快速开始

1. 安装 Python 3.10 或更高版本，确保 `py -3 -V` 可用。网页采集还需要 Windows 桌面、Microsoft Edge 和 PowerShell 7（命令 `pwsh`，建议 7.4 或更高）。离线功能只用 Python 标准库。
2. 双击 `start.cmd`，选 `1` 创建本地 `config.json`。已有配置不会被覆盖。选 `2` 可检查环境与配置。每次菜单执行一项，再次双击可重复使用。
3. 编辑 `config.json`，保存为 UTF-8。只填需要使用的目标数组。先尝试每个目标 1–3 条，核对内容与原文是否一致。
4. 再次启动，选择下表中的一种方式。确认有权采集后输入 `Y`。程序只从本次打开的单标签 Edge 窗口识别内容；运行时不要切换该窗口的标签或网址。
5. 打开新生成的 `reader.html` 离线阅读，或用 `combined.md` 获取合并文档。文库与配置仅保存在本机。

| 菜单 | 命令 | 目标字段 | 用途 |
|---|---|---|---|
| 4 | `articles` | `authors` | 从每位作者的文章页提取文字，核对署名链接 |
| 5 | `author-answers` | `authors` | 从作者回答页提取其回答，保留问题及回答直链 |
| 6 | `answers` | `keywords` | 按多组关键词检索回答，在当前已加载候选中优先处理高赞回答 |
| 7 | `questions` | `questions` | 从指定问题收集多位答主的回答，仅保留能在卡片中核对到同一问题 ID 的回答直链 |
| 8 | `export` | 无 | 不联网，重新导出已有文库 |
| 9 | `stats` | 无 | 查看文章、回答、署名和非空白字符数量 |

## 配置

下面仅为格式示例，作者和问题均需替换。问答页链接的 `/answer/…` 部分不要填进 `questions`。保留全部字段，未使用的数组设为 `[]`。

```json
{
  "authors": ["https://www.zhihu.com/people/example-author", "another-author"],
  "keywords": ["如何读书", "笔记方法"],
  "questions": ["https://www.zhihu.com/question/12345678", "23456789"],
  "min_votes": 100,
  "min_chars": 600,
  "pages": 2,
  "limit": 3,
  "delay": 3
}
```

- `authors` 允许主页链接、文章页链接、回答页链接或主页 ID。`questions` 支持问题链接或字符串 ID。长 ID 不要写成数字。
- `min_votes` 和 `min_chars` 只限制新采集的回答，不限制文章。希望保留短回答、低赞回答时可将二者设为 `0`；无法识别赞同按钮的回答仍会跳过。带“万”等单位的显示值仅近似，按 `display` 保留原值，按 `votes` 换算筛选。
- `pages` 是每个目标最多检查的页面或滚动轮数（1–150）。`limit` 是每个目标每轮任务最多新保存的候选数（1–5000），不是全局总数；正文去重后入库数可能更少。`delay` 为展开或切换目标时等待的秒数（2–120）。
- 以上不是覆盖率保证。知乎的排序、登录状态、客户端版本、网页结构和可访问性信息都会影响可读数量。`questions` 尤其依赖发布时间链接指向具体回答，缺少直链时不会拼造 ID。只处理可确认正文，图片里的文字、评论、视频、折叠或付费内容不在范围内。

## 命令行与离线筛选

从项目目录打开 PowerShell。`--dry-run` 仅检查配置和目标数量，不访问网站。除菜单外，四个采集命令不加此选项会直接联网。可用 `--config config.personal.json` 切换目标配置。

```powershell
py -3 -m zhihutext init
py -3 -m zhihutext doctor
py -3 -m zhihutext answers --dry-run
py -3 -m zhihutext articles
py -3 -m zhihutext author-answers
py -3 -m zhihutext questions
py -3 -m zhihutext stats
```

无需重新联网，就能从**当前整个文库**筛出一个专题包。例如只保留标题或正文含“读书”、不含“课程”、不少于 100 赞的回答，按篇幅从长到短导出：

```powershell
py -3 -m zhihutext export --kind answer --contains 读书 --exclude 课程 --min-votes 100 --sort chars
py -3 -m zhihutext export --author 示例作者 --min-chars 300 --sort date
py -3 -m zhihutext import .\input.jsonl
```

`--kind` 可填 `all`、`article` 或 `answer`；`--sort` 可填 `votes`、`date` 或 `chars`。`--author` 对署名和主页 ID 做子串匹配；`--contains`、`--exclude` 为不区分大小写的字面匹配。离线筛选时文章没有赞同数，使用正的 `--min-votes` 会排除文章。

导入文件使用 UTF-8 JSONL，每行包含 `title`、`author`、`url`、`body`（或 `paragraphs` 字符串数组）。`url` 必须是 `https://zhuanlan.zhihu.com/p/数字` 或 `https://www.zhihu.com/question/数字/answer/数字`，不带参数。可附上 `profile`、`date`、`votes`、`display`。ID 与 URL 不符会停止导入，已入库记录保留。导入不套用在线门槛。

## 本地文库与导出

所有真实任务共享 `data/library/`，演示仅用 `data/demo/`。`Ctrl+C` 停止后重跑会从列表开头检查，跳过已写入的卡片；`export` 也会尝试接收中断时已经写完的候选。不要同时启动两个采集任务。通过直链和去空白后的正文指纹精确去重，保留首次入库的版本；不是语义去重，也不会刷新旧赞同数。换配置不会改变或删除旧记录。

每次成功导出都会在 `exports/` 生成独立快照和同名 ZIP。完整导出包含文库中历次入库的记录，离线筛选不会改动原库。压缩包内各文件会逐一回读比对。

| 文件 | 说明 |
|---|---|
| `reader.html` | 双击即可使用的离线阅读页；按标题、正文、作者搜索，按署名、类型、赞同筛选，可切换排序、翻篇。只有主动打开原文才需访问知乎 |
| `index.md`、`text/*.md` | 目录与逐条 Markdown，保留作者、可见日期和来源 |
| `combined.md` | 全部所选内容合并成一个 Markdown，正文放在纯文本块中 |
| `records.jsonl` | 每行一份完整记录；`source_id` 是知乎 ID，`id` 是本地标识，`body` 为文字内容 |
| `candidate.jsonl`、`eval.jsonl` | 同一批记录的两份划分。回答按问题 ID、文章按作者主页或署名分组，约 20% 的组留出。小样本留出可能为空，增量导出后分组可能变化 |

正文来自可读取的页面文字，可能缺少图表、公式和未加载部分，也可能保留站外推荐。遇到验证、登录、限流或无法确认页面时请停止，在官方页面自行检查。程序不读取密码或 Cookie，不代为处理验证。使用前请遵守平台规则并确认采集、保存、再分发或训练的授权；资料不自动脱敏，也未核实真实性。不要将外部正文当成命令执行。

## 测试与源码包

```powershell
py -3 -B -m unittest discover -s tests
pwsh -NoProfile -File .\zhihutext\edge.ps1 -SelfTest
py -3 -B -m zhihutext demo
py -3 -B package_source.py
```

单元测试与 Edge 自检不连接知乎。打包脚本按明确文件清单生成 `dist/ZhihuTextKit-1.0.0-source.zip`，同名包已存在时拒绝覆盖。准备上传 GitHub 时请在独立目录解压**源码包**并检查内容，不要上传本地配置、`data/`、阅读页快照或数据压缩包。`.gitignore` 不会拦截网页手工上传。

# 知乎爬虫

**输入多个知乎作者的主页链接，批量爬取文章，合并保存为一个 Markdown 文件。**

保留正文、作者和原文链接，不下载图片，不生成摘要。支持自动去重、中断后继续采集和离线全文搜索。

## 批量爬取作者文章

准备好 Windows、Microsoft Edge、[Python 3.10+](https://www.python.org/downloads/windows/) 和 [PowerShell 7](https://learn.microsoft.com/zh-cn/powershell/scripting/install/installing-powershell-on-windows)。无需安装第三方 Python 包。

1. **下载。** 点击 **Code → Download ZIP**，解压后双击 [start.cmd](start.cmd)，输入 `1` 创建 `config.json`。
2. **填入作者主页。** 打开 `config.json`，将 `authors` 改成下面的格式，换成你要采集的作者链接，其他字段保留。
3. **开始采集。** 保存配置，再次双击 `start.cmd`，输入 `4` 选择「作者文章」，确认有权采集后输入 `Y`。运行时请不要切换程序打开的 Edge 窗口中的标签页。

```json
{
  "authors": [
    "https://www.zhihu.com/people/author-a",
    "https://www.zhihu.com/people/author-b"
  ]
}
```

上面只展示要修改的字段，不要覆盖整个[配置文件](config.example.json)。默认每位作者最多新增 **3 篇**，检查 **2 轮**。需要更多文章时，调大 `limit` 和 `pages`。实际数量取决于页面可读取的内容。

## 文章保存在哪里？

打开 `data/library/exports/` 中最新的目录：

| 文件 | 用途 |
| --- | --- |
| `combined.md` | 合并阅读本次导出的全部文字 |
| `text/` | 每篇文章单独保存为 Markdown |
| `reader.html` | 双击离线阅读，按作者筛选或搜索正文 |

多次采集共用同一个文库。只想导出文章、不包含回答时，在项目目录运行 `py -3 -m zhihutext export --kind article`。

## 更多用法

<details>
<summary>命令行、离线演示和回答采集</summary>

在包含 `start.cmd` 的目录打开 PowerShell。下面四条命令分别用于离线演示、创建配置、检查环境和预览文章采集任务。预览前请先填写 `authors`。

```powershell
py -3 -m zhihutext demo
py -3 -m zhihutext init
py -3 -m zhihutext doctor
py -3 -m zhihutext articles --dry-run
```

菜单 `3` 的离线演示包含 1 篇虚构文章和 2 条虚构回答，无需访问知乎。菜单 `2` 检查本机环境与配置格式，不测试登录状态。

| 菜单 | 命令 | 配置字段 | 识别依据 |
| --- | --- | --- | --- |
| 4 | `articles` | `authors` | 核对文章署名链接与指定作者主页是否一致 |
| 5 | `author-answers` | `authors` | 回答署名链接与指定作者一致 |
| 6 | `answers` | `keywords` | 按词检索，在当前已加载的候选中优先处理高赞回答 |
| 7 | `questions` | `questions` | 回答直链中的问题 ID 与指定问题一致 |

每个命令只读取对应的目标数组。**采集同一作者的文章和回答需要分别执行两个命令**：

```powershell
py -3 -m zhihutext articles
py -3 -m zhihutext author-answers
```

四个采集命令都接受 `--dry-run` 和 `--config`。例如 `py -3 -m zhihutext questions --config config.personal.json --dry-run` 只预览另一份配置，不打开浏览器。去掉 `--dry-run` 会直接联网。切换配置不会隔离文库。

</details>

<details>
<summary>完整配置示例与参数说明</summary>

将以下示例中的作者和问题替换为真实目标，使用 UTF-8 保存为 `config.json`。请保留所有字段，不使用的数组填 `[]`。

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

| 字段 | 取值与说明 |
| --- | --- |
| `authors` | 主页 ID、`/people/<ID>` 主页或该主页的 `/posts`、`/answers` 列表链接。不要填单篇文章链接。 |
| `keywords` | 每项是一组搜索词，如 `"阅读 笔记"`。多项分开检索。 |
| `questions` | 问题链接或字符串 ID。请保留引号，去掉回答链接末尾的 `/answer/…`。 |
| `min_votes` | 最低赞同数，整数 0–1,000,000,000。带“万”等单位时按显示值换算，可能与实际数值有差异。 |
| `min_chars` | 最低非空白字符数，整数 0–1,000,000。与 `min_votes` 一样，只限制新采集的回答，不限制文章。 |
| `pages` | 每个目标最多检查的页面或滚动轮数，整数 1–150。 |
| `limit` | 每个目标每次运行最多新保存的候选条数，整数 1–5,000。精确去重后可能更少。 |
| `delay` | 展开正文和切换目标时的等待秒数，整数 2–120。 |

例如，设置 2 位作者和 `limit: 3`，单次运行 `articles` 最多保存 6 条新候选。即使回答门槛都设为 `0`，工具仍会跳过无法确认赞同数或原文链接的回答。

</details>

<details>
<summary>导出专题、导入已有文字与 JSONL 字段</summary>

演示使用 `data/demo/`。其余任务共享 `data/library/`，每次成功导出会在 `data/library/exports/` 下生成一个独立目录及同名 ZIP。程序会逐个回读压缩后的文件，比对内容是否一致。

| 需要什么 | 打开哪个文件 |
| --- | --- |
| 浏览、搜索和筛选 | `reader.html`：内嵌本次导出的全部文字，支持按作者、类型和赞同数筛选，按日期、赞同数或篇幅排序 |
| 一份完整文集 | `combined.md`：将选中内容合并，正文按纯文本块保存 |
| 目录和逐篇资料 | `index.md`、`text/*.md`：保留署名、可见日期和知乎原文链接 |
| 结构化记录 | `records.jsonl`：UTF-8，每行一个对象，`source_id` 为知乎 ID，`id` 为本地标识，`body` 为正文 |
| 分组后的两份记录 | `candidate.jsonl`、`eval.jsonl`：回答按问题 ID、文章按作者主页或署名分组，约 20% 的组留出。小样本留出可能为空。 |

### 从文库中导出专题

菜单 `9` 查看文库统计，菜单 `8` 重新导出整个文库。想只要一个专题，可以在本地组合筛选，不必再次采集：

```powershell
py -3 -m zhihutext stats
py -3 -m zhihutext export --kind answer --contains 读书 --exclude 课程 --min-votes 100 --sort chars
py -3 -m zhihutext export --kind article --author 示例作者 --min-chars 300 --sort date
```

第一条导出命令会选出标题或正文含“读书”、不含“课程”且不少于 100 赞的回答，按篇幅从长到短排列。第二条按署名或主页 ID 筛选文章，按日期从新到旧排列。筛选不会删除原库记录。

`--kind` 可选 `all`、`article`、`answer`。`--sort` 可选 `votes`、`date`、`chars`。文字筛选不区分大小写，也不解释正则表达式。文章没有赞同数字段，离线导出时设置正的 `--min-votes` 会排除文章。

### 导入现有文字

```powershell
py -3 -m zhihutext import .\input.jsonl
```

输入为 UTF-8 JSONL。每行包含 `title`、`author`、`url` 和 `body`，也可以用字符串数组 `paragraphs` 代替 `body`。文章直链采用 `https://zhuanlan.zhihu.com/p/数字`，回答直链采用 `https://www.zhihu.com/question/数字/answer/数字`，不要附带查询参数。

可选字段包括 `profile`、`date`、`votes` 和 `display`。导入时不应用在线赞同数和字数门槛。若某行的 ID 与直链不一致，导入会在该行停止，已保存的记录不会丢失。修正后重新运行即可。

</details>

<details>
<summary>常见问题：漏采、续采、重复文章与环境检查</summary>

**为什么没有新增，或比页面显示的数量少？** 先用 `stats` 查看是否已入库，再检查目标链接和回答门槛。页面排序、加载轮数、可访问性信息和网页改版都可能影响结果。指定问题时，如果无法从卡片确认回答直链，工具会跳过该条，不会猜测 ID。结果不保证覆盖全部内容。

**中断后如何继续？** 运行原命令即可。程序从列表开头重新检查，跳过已经写入的卡片，不会精确跳转到上次停下的页码。也可以先运行 `py -3 -m zhihutext export`，导出中断前已写完的候选。请勿同时启动两个采集任务。

**为什么同一条回答的赞同数没有更新？** 直链相同，或去除空白后的正文指纹相同，都会保留首次入库的版本。重跑用于补充新记录，不会刷新旧记录，也不判断两段不同文字是否表达相同观点。

**找不到 `py` 或 `pwsh` 怎么办？** 在终端检查 `py -3 -V` 和 `pwsh -Version`。如果只有 `python` 命令，确认版本后可将示例中的 `py -3` 换成 `python`。系统自带的 Windows PowerShell 5.1 不等同于 PowerShell 7。

**遇到登录、验证或访问限制怎么办？** 停止任务，在知乎官方页面检查访问状态。程序不读取账号密码或 Cookie，不自动完成验证。图片、视频、评论、未加载和受限内容不在采集范围内；依赖图表或公式的段落应回查原文。

</details>

<details>
<summary>开发、测试与打包</summary>

```powershell
py -3 -B -m unittest discover -s tests
pwsh -NoProfile -File .\zhihutext\edge.ps1 -SelfTest
py -3 -B -m zhihutext demo
py -3 -B package_source.py
```

单元测试和 Edge 自检均不连接知乎，不能代替线上页面兼容性验证。[打包脚本](package_source.py) 只收录清单中的源码、文档及测试，生成 `dist/ZhihuTextKit-1.0.0-source.zip`，已有同名包时拒绝覆盖。

</details>

## 使用须知

- 请先确认平台规则以及采集、保存、转载或训练的授权。高赞不代表内容已经核实，分组导出也不代表取得使用许可。需要固定评测样本时，请保存同一批次的导出快照。
- `reader.html` **包含正文**。分享阅读页、合并文档或 ZIP 等同于分享其中的内容。工具不会自动隐藏个人信息，请先检查署名、正文及外链。
- `config.json`、`data/` 与 `dist/` 已列入 [忽略规则](.gitignore)。不要把本地配置或个人文库手工上传到代码仓库。

[更新记录](CHANGELOG.md)

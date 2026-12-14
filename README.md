# 知乎爬虫

输入一个或多个知乎作者的主页链接，批量爬取文章并保存为 Markdown。每篇文章都保留作者和原文链接，也可以合并成一个文件，方便离线阅读和搜索。

工具只保存文字，不下载图片，不生成摘要。也支持按作者、关键词或指定问题收集回答。

## 怎么用

网页采集需要 Windows、Microsoft Edge、[Python 3.10+](https://www.python.org/downloads/windows/) 和 [PowerShell 7](https://learn.microsoft.com/zh-cn/powershell/scripting/install/installing-powershell-on-windows)。不需要安装第三方 Python 包。

1. 在 GitHub 点击 **Code → Download ZIP**，解压后双击 [start.cmd](start.cmd)，输入 `1` 创建 `config.json`。
2. 打开 `config.json`，把 `"authors": [],` 这一行替换成下面的内容。将示例链接换成你要采集的作者主页，保留其他设置。

   ```text
   "authors": [
     "https://www.zhihu.com/people/author-a",
     "https://www.zhihu.com/people/author-b"
   ],
   ```

3. 保存配置，再次双击 `start.cmd`，输入 `4` 选择「作者文章」，确认后输入 `Y`。采集时请勿切换程序打开的 Edge 窗口中的标签页。

默认每位作者每次最多新增 **3 篇**，最多翻 **2 轮**。想多爬一些，可以调大 [配置文件](config.example.json) 里的 `limit` 和 `pages`。中途停止后，重新运行即可跳过已保存的文章。

## 结果保存在哪里？

打开 `data/library/exports/` 下最新的文件夹：

- `combined.md`：合并后的文集。
- `text/`：每篇内容单独保存为一个 Markdown 文件。
- `reader.html`：双击打开，在浏览器里离线搜索、筛选和阅读。
- `records.jsonl`：每行一条记录，方便用其他工具处理。

文章和回答共用一个本地文库。如果只想导出文章，在项目目录打开 PowerShell，运行 `py -3 -m zhihutext export --kind article`。

## 怎么爬回答？

| 想收集的内容 | 在 `config.json` 里填写 | 启动菜单 |
| --- | --- | --- |
| 某位作者写过的回答 | `authors`：作者主页链接 | `5` 作者回答 |
| 与某个主题相关的回答 | `keywords`：搜索关键词 | `6` 搜索回答 |
| 同一个问题下的不同回答 | `questions`：知乎问题链接 | `7` 指定问题 |

默认只保存至少 **100 赞、600 个非空白字符**的回答。修改 `min_votes` 和 `min_chars` 即可调整门槛。这两个设置不影响文章采集。

请遵守知乎平台规则，仅采集有权保存的内容。工具只能读取页面上可见的文字，不保证采全。遇到登录或验证提示时，请先停止任务并在知乎页面检查访问状态。

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

from . import __version__, zhihu
from .core import ROOT, EXAMPLE, Store, TARGETS, export, load_config, validate

CONFIG = ROOT / 'config.json'
MODES = {'articles': '作者文章', 'author-answers': '作者回答', 'answers': '关键词回答', 'questions': '指定问题的回答'}
INPUTS = {'authors': '作者主页链接', 'keywords': '关键词', 'questions': '知乎问题链接'}
UNITS = {'authors': '每位作者', 'keywords': '每个关键词', 'questions': '每个问题'}


def demo():
    store = Store(ROOT / 'data' / 'demo')
    examples = [('article', '林舟', '把阅读笔记写短', '用三句话记住这一章：问题、证据、待核对之处。', 0),
                ('answer', '林舟', '如何坚持做读书笔记？', '把记笔记变成翻完一章时的最后一步。', 523),
                ('answer', '小麦', '如何坚持做读书笔记？', '我喜欢在通勤时回看昨天留下的问题。', 185)]
    for number, (kind, author, title, body, votes) in enumerate(examples, 1):
        entry = dict(kind=kind, author=author, title='【虚构演示】' + title, body=body,
                     source_id=str(number), url=f'https://example.invalid/demo/{number}')
        if kind == 'answer':
            entry.update(qid='100', votes=votes, display=str(votes))
        store.save(entry)
    return store


def doctor():
    print(f'Zhihu-Spider {__version__} · Python {sys.version.split()[0]}')
    print('PowerShell 7：' + ('已找到' if shutil.which('pwsh') else '未找到'))
    edge = any((Path(os.environ[key]) / 'Microsoft/Edge/Application/msedge.exe').is_file()
               for key in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA') if key in os.environ)
    print('Windows Edge：' + ('已找到' if os.name == 'nt' and edge else '未找到，仍可离线使用'))
    if CONFIG.is_file():
        load_config(CONFIG)
        print('配置格式正确。')
    else:
        print('可以直接在菜单里粘贴链接，不需要创建配置文件。')


def ask_targets(key, existing):
    separator = '分号' if key == 'keywords' else '空格'
    print(f'请输入{INPUTS[key]}，多个用{separator}或换行隔开。输完后空一行，按回车继续。')
    if existing:
        print('直接按回车，沿用配置文件里的名单：' + '、'.join(existing))
    pattern = r'[;；]+' if key == 'keywords' else r'[\s,，;；、]+'
    targets = []
    while line := input('> ').strip():
        values = [item.strip() for item in re.split(pattern, line) if item.strip()]
        if not values:
            raise ValueError(f'请填写{INPUTS[key]}。')
        targets.extend(values)
    return targets or existing


def prepare(args, interactive):
    key = TARGETS[args.command]
    path = args.config or (CONFIG if not args.target and CONFIG.is_file() else EXAMPLE)
    cfg = load_config(path)
    if interactive:
        cfg[key] = ask_targets(key, cfg[key])
    elif args.target:
        cfg[key] = args.target
    if not cfg[key]:
        raise ValueError(f'还没有{INPUTS[key]}。请在菜单里输入，或在命令中用 --target 指定。')
    for field in ('limit', 'pages', 'min_votes', 'min_chars'):
        value = getattr(args, field, None)
        if value is not None:
            cfg[field] = value
    cfg = validate(cfg)
    unit = '篇' if args.command == 'articles' else '条'
    if interactive:
        number = input(f"{UNITS[key]}最多存多少{unit}？回车默认 {cfg['limit']} {unit}：").strip()
        if number:
            if not number.isdecimal() or len(number) > 4 or not 1 <= int(number) <= 5000:
                raise ValueError('数量请填 1 到 5000 之间的整数。')
            cfg['limit'] = int(number)
    print(f"{MODES[args.command]}：{'、'.join(cfg[key])}")
    print(f"{UNITS[key]}最多新增 {cfg['limit']} {unit}，最多查看 {cfg['pages']} 轮。")
    if args.command != 'articles':
        print(f"只存至少 {cfg['min_votes']} 赞、正文不少于 {cfg['min_chars']} 个非空白字符的回答。")
    return cfg


def execute(args, interactive=False):
    command = args.command
    if command == 'init':
        if not CONFIG.exists():
            with CONFIG.open('xb') as output:
                output.write(EXAMPLE.read_bytes())
        print(f'配置文件：{CONFIG}（已有文件不覆盖）')
        return
    if command == 'doctor':
        doctor()
        return
    if command in TARGETS:
        cfg = prepare(args, interactive)
        if args.dry_run:
            print('只预览，不联网。')
            return
        if interactive and input('确认有权保存这些内容？输入 Y 开始，其他键取消：').strip().lower() != 'y':
            print('已取消，没有访问知乎。')
            return
    store = demo() if command == 'demo' else Store(ROOT / 'data' / 'library')
    filters = {}
    if command in TARGETS:
        zhihu.collect(store, cfg, command)
    elif command == 'import':
        print(f'新增 {zhihu.import_jsonl(store, args.source)} 条。')
    elif command == 'export':
        if (store.root / 'job.json').exists():
            import json
            job = json.loads((store.root / 'job.json').read_text(encoding='utf-8'))
            zhihu.ingest(store, {'min_votes': job['votes'], 'min_chars': job['chars']})
        filters = {key: value for key, value in vars(args).items() if key != 'command'}
    elif command == 'stats':
        rows = list(store.records())
        articles = sum(row['kind']=='article' for row in rows)
        print(f"文章 {articles} 篇 · 回答 {len(rows)-articles} 条 · {len({row['author'] for row in rows})} 个署名 · {sum(row['chars'] for row in rows)} 字")
        return
    folder = export(store, **filters)
    print(f'离线阅读（双击打开）：{folder / "reader.html"}\n合并文档：{folder / "combined.md"}\n压缩包：{folder.with_suffix(".zip")}')


def menu():
    print('Zhihu-Spider · 知乎爬虫\n想保存作者的文章，直接选 4\n'
          '1 创建配置   2 环境检查   3 离线演示\n'
          '4 作者文章   5 作者回答   6 搜索回答   7 指定问题\n'
          '8 导出文库   9 文库统计   0 退出')
    options = ['init', 'doctor', 'demo', *MODES, 'export', 'stats']
    choice = input('选择编号：').strip()
    if choice == '0':
        return None
    if choice not in list('123456789'):
        raise ValueError('请输入 0 至 9。')
    return options[int(choice)-1]


def main(argv=None):
    parser = argparse.ArgumentParser(prog='zhihutext', description='知乎爬虫 · 批量保存文章和回答，离线阅读')
    parser.add_argument('--version', action='version', version=__version__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name, help_text in [('menu', '启动菜单'), ('init', '创建配置'), ('doctor', '环境检查'), ('demo', '离线演示'), ('stats', '文库统计')]:
        commands.add_parser(name, help=help_text)
    commands.add_parser('import', help='导入知乎 JSONL').add_argument('source', type=Path)
    for name, help_text in MODES.items():
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument('--target', action='append', help=INPUTS[TARGETS[name]] + '，有多个就重复使用此选项')
        sub.add_argument('--config', type=Path, help='指定配置文件。直接用 --target 时默认不读个人配置')
        sub.add_argument('--limit', type=int, help=UNITS[TARGETS[name]] + '最多新增多少条')
        sub.add_argument('--pages', type=int, help='最多查看多少轮')
        if name != 'articles':
            sub.add_argument('--min-votes', type=int, help='最低赞同数')
            sub.add_argument('--min-chars', type=int, help='正文至少有多少个非空白字符')
        sub.add_argument('--dry-run', action='store_true', help='只预览，不联网、不写入文库')
    output = commands.add_parser('export', help='筛选并离线导出文库')
    output.add_argument('--kind', choices=['all','article','answer'], default='all')
    output.add_argument('--sort', choices=['votes','chars','date'], default='votes')
    for key in ['author','contains','exclude']:
        output.add_argument('--' + key, default='')
    for key in ['min-votes','min-chars']:
        output.add_argument('--' + key, type=int, default=0)
    args = parser.parse_args(argv)
    try:
        interactive = args.command == 'menu'
        if interactive:
            command = menu()
            if not command:
                return 0
            args = parser.parse_args([command])
        execute(args, interactive)
    except KeyboardInterrupt:
        print('已停止，已保存的记录保留。', file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, EOFError) as error:
        print(f'停止：{error}', file=sys.stderr)
        return 1
    return 0

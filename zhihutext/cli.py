import argparse
import os
import shutil
import sys
from pathlib import Path

from . import __version__, zhihu
from .core import ROOT, EXAMPLE, Store, TARGETS, export, load_config

CONFIG = ROOT / 'config.json'
MODES = {'articles': '作者文章', 'author-answers': '作者回答', 'answers': '关键词回答', 'questions': '指定问题的回答'}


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
    print(f'ZhihuTextKit {__version__} · Python {sys.version.split()[0]}')
    print('PowerShell 7：' + ('已找到' if shutil.which('pwsh') else '未找到'))
    edge = any((Path(os.environ[key]) / 'Microsoft/Edge/Application/msedge.exe').is_file()
               for key in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA') if key in os.environ)
    print('Windows Edge：' + ('已找到' if os.name == 'nt' and edge else '未找到，仍可离线使用'))
    if CONFIG.is_file():
        load_config(CONFIG)
        print('配置格式正确。')
    else:
        print('请先创建 config.json。')


def execute(args):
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
        cfg = load_config(args.config)
        targets = cfg[TARGETS[command]]
        if not targets:
            raise ValueError(f'请先填写配置中的 {TARGETS[command]}。')
        print(f"{MODES[command]}：{len(targets)} 个目标，每目标最多 {cfg['pages']} 轮，新增上限 {cfg['limit']} 条。")
        if args.dry_run:
            print('只预览，不联网。')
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
    print(f'离线阅读：{folder / "reader.html"}\n合并文档：{folder / "combined.md"}\n数据包：{folder.with_suffix(".zip")}')


def menu():
    print('知页 · ZhihuTextKit\n1 创建配置   2 环境检查   3 离线演示\n4 作者文章   5 作者回答   6 搜索回答   7 指定问题\n8 导出文库   9 文库统计   0 退出')
    options = ['init', 'doctor', 'demo', *MODES, 'export', 'stats']
    choice = input('选择编号：').strip()
    if choice == '0':
        return 0
    if choice not in list('123456789'):
        raise ValueError('请输入 0 至 9。')
    command = options[int(choice)-1]
    if command in MODES and input('请确认有权采集，输入 Y 开始联网：').strip().lower() != 'y':
        return 0
    return main([command])


def main(argv=None):
    parser = argparse.ArgumentParser(prog='zhihutext', description='知页 · 知乎纯文字采集与离线阅读')
    parser.add_argument('--version', action='version', version=__version__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name, help_text in [('menu', '启动菜单'), ('init', '创建配置'), ('doctor', '环境检查'), ('demo', '离线演示'), ('stats', '文库统计')]:
        commands.add_parser(name, help=help_text)
    commands.add_parser('import', help='导入知乎 JSONL').add_argument('source', type=Path)
    for name, help_text in MODES.items():
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument('--config', type=Path, default=CONFIG)
        sub.add_argument('--dry-run', action='store_true', help='仅预览')
    output = commands.add_parser('export', help='筛选并离线导出文库')
    output.add_argument('--kind', choices=['all','article','answer'], default='all')
    output.add_argument('--sort', choices=['votes','chars','date'], default='votes')
    for key in ['author','contains','exclude']:
        output.add_argument('--' + key, default='')
    for key in ['min-votes','min-chars']:
        output.add_argument('--' + key, type=int, default=0)
    args = parser.parse_args(argv)
    try:
        if args.command == 'menu':
            return menu()
        execute(args)
    except KeyboardInterrupt:
        print('已停止，已保存的记录保留。', file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, EOFError) as error:
        print(f'停止：{error}', file=sys.stderr)
        return 1
    return 0

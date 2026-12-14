"""Exchange visible Zhihu text with the Windows Edge adapter."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from decimal import Decimal

from .core import ROOT, TARGETS, atomic_json, profile


ANSWER = re.compile(r'https://www\.zhihu\.com/question/([0-9]+)/answer/([0-9]+)')
ARTICLE = re.compile(r'https://zhuanlan\.zhihu\.com/p/([0-9]+)')
RESTRICTED = re.compile(r'试读结束|登录后查看全文|付费解锁|购买后继续阅读|剩余内容需付费|开通盐选会员|'
                        r'^\s*(?:展开阅读全文|阅读全文|继续阅读|查看完整回答|收起)\s*$', re.M)


def parse(row):
    url = row.get('url', '')
    answer = ANSWER.fullmatch(url)
    article = ARTICLE.fullmatch(url)
    if not (article or answer):
        raise ValueError('只接受知乎文章或回答的规范直链。')
    source_id = (article or answer).groups()[-1]
    if str(row.get('source_id', row.get('id', source_id))) != source_id:
        raise ValueError('来源 ID 与直链不一致。')
    title = row.get('title', '').strip()
    author = row.get('author', '').strip()
    parts = row.get('paragraphs', [])
    if not isinstance(parts, list):
        raise ValueError('paragraphs 必须是文本数组。')
    text = row.get('body') or '\n\n'.join(parts)
    text = text.replace('\ufffc', '').replace('\u200b', '').strip()
    if not (title and author and text) or RESTRICTED.search(text):
        raise ValueError('缺少署名、标题、正文或疑似受限预览。')
    entry = dict(kind='answer' if answer else 'article', title=title, author=author,
                 body=text, url=url, source_id=source_id, date=row.get('date') or '')
    if not isinstance(entry['date'], str):
        raise ValueError('日期字段必须是字符串。')
    if row.get('captured'):
        entry['captured'] = row['captured']
    if answer:
        if str(row.get('qid', answer[1])) != answer[1]:
            raise ValueError('问题 ID 与直链不一致。')
        display = re.sub(r'[\s，,]', '', str(row.get('display') or row.get('votes', 0)))
        score = re.fullmatch(r'([0-9]{1,12}(?:\.[0-9]{1,5})?)([万千亿]?)', display)
        if not score:
            raise ValueError('无效赞同数。')
        votes = round(Decimal(score[1]) * {'': 1, '千': 1000, '万': 10000, '亿': 100000000}[score[2]])
        if int(row.get('votes', votes)) != votes:
            raise ValueError('赞同数与显示值不一致。')
        entry.update(qid=answer[1], votes=votes, display=display, query=row.get('query', ''))
    if row.get('profile'):
        entry['profile'] = profile(row['profile'])
    return entry


def import_jsonl(store, source):
    count = 0
    with Path(source).open(encoding='utf-8-sig') as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                count += int(store.save(parse(json.loads(line))))
            except (ValueError, AttributeError, TypeError) as error:
                raise ValueError(f'第 {number} 行无效，前面已保存的记录保留。') from error
    return count


def eligible(row, mode, targets):
    if mode in ('articles', 'author-answers'):
        return row['kind'] == ('article' if mode == 'articles' else 'answer') and row.get('profile') in targets
    if mode == 'questions':
        return row['kind'] == 'answer' and row['qid'] in targets
    return mode == 'answers' and row['kind'] == 'answer' and row.get('query') in targets


def ingest(store, cfg):
    count = 0
    for file in sorted((store.root / 'inbox').glob('*.json')):
        try:
            source = json.loads(file.read_text(encoding='utf-8-sig'))
            row = parse(source)
        except (ValueError, AttributeError, TypeError):
            print(f'跳过无法确认的条目：{file.name}')
            continue
        if source.get('mode') and not eligible(row, source['mode'], [source.get('target')]):
            print(f'跳过来源不一致的条目：{file.name}')
            continue
        if row['kind'] == 'answer' and (row['votes'] < source.get('threshold_votes', cfg['min_votes']) or
                                        len(re.sub(r'\s+', '', row['body'])) < source.get('threshold_chars', cfg['min_chars'])):
            continue
        count += int(store.save(row))
    return count


def collect(store, cfg, mode):
    if os.name != 'nt' or not shutil.which('pwsh'):
        raise RuntimeError('知乎采集需要 Windows、PowerShell 7 和 Microsoft Edge。')
    targets = cfg[TARGETS[mode]]
    if not targets:
        raise ValueError(f'请先在 config.json 中填写 {TARGETS[mode]}。')
    inbox = store.root / 'inbox'
    inbox.mkdir(exist_ok=True)
    job = store.root / 'job.json'
    atomic_json(job, dict(mode=mode, targets=targets, pages=cfg['pages'], limit=cfg['limit'],
                          delay=cfg['delay'], votes=cfg['min_votes'], chars=cfg['min_chars']))
    try:
        status = subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-File',
                                 str(ROOT / 'zhihutext' / 'edge.ps1'), '-JobPath', str(job)]).returncode
    finally:
        print(f'已入库 {ingest(store, cfg)} 条新记录。')
    if status:
        raise RuntimeError('页面状态异常，已停止。可通过 export 导出已取得的记录。')

import json
import re
import tempfile
import zipfile
from datetime import date, datetime
from hashlib import sha256
from html import escape
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / 'config.example.json'
TARGETS = {'articles': 'authors', 'author-answers': 'authors', 'answers': 'keywords', 'questions': 'questions'}
LABELS = {'article': '文章', 'answer': '回答'}


def digest(text):
    return sha256(text.encode('utf-8')).hexdigest()


def normalize(value):
    if not isinstance(value, str):
        raise ValueError('主页或问题 ID 请使用字符串。')
    return value.strip().replace(r'\:', ':').replace(r'\.', '.')


def profile(value):
    match = re.fullmatch(r'(?:https://www\.zhihu\.com/people/)?([a-zA-Z0-9_-]{1,100})(?:/posts|/answers)?/?', normalize(value))
    if not match:
        raise ValueError('请填写知乎作者主页或主页 ID。')
    return match[1]


def question(value):
    match = re.fullmatch(r'(?:https://www\.zhihu\.com/question/)?([0-9]{1,30})/?(?:[?#].*)?', normalize(value))
    if not match:
        raise ValueError('请填写知乎问题页或数字问题 ID，不是回答链接。')
    return match[1]


def validate(cfg):
    limits = {'pages': (1, 150), 'limit': (1, 5000), 'delay': (2, 120),
              'min_votes': (0, 10**9), 'min_chars': (0, 10**6)}
    if not isinstance(cfg, dict) or set(cfg) != set(limits) | set(TARGETS.values()):
        raise ValueError('配置字段与 config.example.json 不符。')
    result = dict(cfg)
    for key, (low, high) in limits.items():
        if type(cfg[key]) is not int or not low <= cfg[key] <= high:
            raise ValueError(f'{key} 必须为 {low} 至 {high} 之间的整数。')
    for key, parse in [('authors', profile), ('questions', question), ('keywords', str.strip)]:
        entries = cfg[key]
        if not isinstance(entries, list) or any(not isinstance(item, str) or not item.strip()
                                               or len(item) > 300 or not item.isprintable() for item in entries):
            raise ValueError(f'{key} 需要字符串数组，不使用时填 []。')
        result[key] = list(dict.fromkeys(parse(item) for item in entries))
    return result


def load_config(path):
    return validate(json.loads(Path(path).read_text(encoding='utf-8-sig')))


def atomic_json(target, value):
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_name(uuid4().hex + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
    temp.replace(target)


class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.saved = self.root / 'saved'
        self.saved.mkdir(parents=True, exist_ok=True)
        self.urls = set()
        self.hashes = set()
        for item in self.records():
            self.urls.add(item['url'])
            self.hashes.add(item['text_sha256'])

    def records(self):
        for file in sorted(self.saved.glob('*.json')):
            yield json.loads(file.read_text(encoding='utf-8'))

    def save(self, item):
        compact = re.sub(r'\s+', '', item['body'])
        if not compact or item['kind'] not in LABELS:
            raise ValueError('正文为空或类型未知。')
        fingerprint = digest(compact)
        if item['url'] in self.urls or fingerprint in self.hashes:
            return False
        row = dict(item, id=digest(item['url'])[:24], chars=len(compact), text_sha256=fingerprint,
                   verified=False, license_status='not_verified', use='reference_only')
        row.setdefault('captured', date.today().isoformat())
        atomic_json(self.saved / (row['id'] + '.json'), row)
        self.urls.add(row['url'])
        self.hashes.add(fingerprint)
        return True


def select(rows, *, kind='all', contains='', exclude='', author='', min_votes=0, min_chars=0, sort='votes'):
    if min_votes < 0 or min_chars < 0:
        raise ValueError('筛选阈值不能为负数。')
    selected = []
    for row in rows:
        if kind != 'all' and row['kind'] != kind:
            continue
        if row.get('votes', 0) < min_votes:
            continue
        if min_chars and (row['chars'] if 'chars' in row else len(re.sub(r'\s+', '', row['body']))) < min_chars:
            continue
        if author.casefold() not in (row['author'] + ' ' + row.get('profile', '')).casefold():
            continue
        if contains or exclude:
            text = (row['title'] + '\n' + row['body']).casefold()
            if contains.casefold() not in text or (exclude and exclude.casefold() in text):
                continue
        selected.append(row)
    def rank(row):
        if sort == 'date':
            return re.sub('[^0-9]', '', row.get('date', ''))[:12].ljust(12, '0')
        if sort == 'chars':
            return row.get('chars', len(row['body']))
        return row.get('votes', -1)
    return sorted(selected, key=rank, reverse=True)


def group(row):
    if row['kind'] == 'answer':
        return 'question:' + row['qid']
    return 'author:' + (row.get('profile') or row['author'])


def label(text):
    return re.sub(r'([\\`*_\[\]|])', r'\\\1', escape(' '.join(text.split()), quote=False))


def markdown(row):
    meta = [label(row['author']), label(row.get('date', '')), LABELS[row['kind']]]
    if row.get('display'):
        meta.append(row['display'] + ' 赞同')
    meta.append(f"[知乎原文]({row['url']})")
    fence = '`' * max([3] + [len(token) + 1 for token in re.findall('`+', row['body'])])
    return f"# {label(row['title'])}\n\n{' · '.join(filter(None, meta))}\n\n{fence}text\n{row['body']}\n{fence}\n"


def export(store, **filters):
    rows = select(store.records(), **filters)
    if not rows:
        raise ValueError('当前没有匹配记录。请检查筛选条件或先运行采集。')
    groups = sorted({group(row) for row in rows}, key=digest)
    held = set(groups[:round(len(groups) / 5)])
    output = store.root / 'exports'
    output.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=output, prefix=datetime.now().strftime('%Y%m%d-%H%M%S-')))
    (folder / 'text').mkdir()
    lines = ['# 知乎文字索引', '', f'共 {len(rows)} 条 · [离线阅读](reader.html) · [合并原文](combined.md)', '']
    with (folder / 'combined.md').open('w', encoding='utf-8') as combined:
        for row in rows:
            row['split'] = 'eval' if group(row) in held else 'candidate'
            relative = f"text/{row['id']}.md"
            document = markdown(row)
            (folder / relative).write_text(document, encoding='utf-8')
            combined.write(document + '\n---\n\n')
            lines.append(f"- {LABELS[row['kind']]} · {label(row['author'])} · [{label(row['title'])}]({relative}) · [原文]({row['url']})")
    (folder / 'index.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    for name in ('records', 'candidate', 'eval'):
        with (folder / (name + '.jsonl')).open('w', encoding='utf-8') as stream:
            for row in rows:
                if name == 'records' or row['split'] == name:
                    stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    template = (ROOT / 'zhihutext' / 'reader.html').read_text(encoding='utf-8')
    payload = json.dumps(rows, ensure_ascii=False).replace('<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026')
    (folder / 'reader.html').write_text(template.replace('__RECORDS__', payload), encoding='utf-8')
    files = {path.relative_to(folder).as_posix(): path for path in folder.rglob('*') if path.is_file()}
    archive = folder.with_suffix('.zip')
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED) as bundle:
        for name, path in files.items():
            bundle.write(path, name)
    with zipfile.ZipFile(archive) as bundle:
        if set(files) != set(bundle.namelist()) or any(bundle.read(name) != path.read_bytes() for name, path in files.items()):
            raise OSError('导出压缩包回读校验失败。')
    return folder

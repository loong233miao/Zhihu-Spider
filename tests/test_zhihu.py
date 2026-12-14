import json
import tempfile
import unittest
from pathlib import Path

from zhihutext.core import Store, export, load_config, EXAMPLE
from zhihutext.zhihu import import_jsonl, parse, ingest


class ZhihuTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = Store(self.root)
        self.answer = dict(title='怎样阅读？', id='2011111111111111999', qid='12',
                           url='https://www.zhihu.com/question/12/answer/2011111111111111999',
                           body='普通的回答内容', author='示例', votes=14000, display='1.4万')

    def test_missing_keys_and_forged_ids(self):
        for changed in [dict(id='99'), dict(url='https://www.zhihu.com/question/12/answer/4?q=0'),
                        dict(body='阅读全文'), dict(body='试读结束'), dict(title='')]:
            with self.assertRaises(ValueError):
                parse({**self.answer, **changed})

    def test_import(self):
        path = self.root / 'source.jsonl'
        post = dict(title='文章', author='作者', id='12', paragraphs=['一', '二'],
                    url='https://zhuanlan.zhihu.com/p/12', profile='sample')
        path.write_text('\n'.join(json.dumps(row) for row in [self.answer, post]), encoding='utf-8')
        self.assertEqual(import_jsonl(self.store, path), 2)
        self.assertEqual(import_jsonl(self.store, path), 0)
        rows = list(self.store.records())
        self.assertEqual(next(row for row in rows if row['kind'] == 'answer')['source_id'], self.answer['id'])
        self.assertEqual(next(row for row in rows if row['kind'] == 'article')['body'], '一\n\n二')
        self.assertTrue((export(self.store) / 'index.md').is_file())

    def test_ingest_filters(self):
        cfg = load_config(EXAMPLE)
        staging = self.store.root / 'inbox'
        staging.mkdir()
        (staging / 'answer-1.json').write_text(json.dumps(self.answer), encoding='utf-8')
        self.assertEqual(ingest(self.store, cfg), 0)
        cfg['min_chars'] = 1
        self.assertEqual(ingest(self.store, cfg), 1)
        self.assertEqual(ingest(self.store, cfg), 0)

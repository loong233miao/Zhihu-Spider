import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from zhihutext.core import EXAMPLE, Store, export, load_config, profile, question, select, validate
from zhihutext.zhihu import parse, eligible


def answer(number='111', qid='123', body='适合阅读的笔记', author='甲', votes=200):
    return parse(dict(url=f'https://www.zhihu.com/question/{qid}/answer/{number}',
                      body=body, title='问题', author=author, votes=votes, profile='alice'))


class LibraryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.store = Store(self.folder)

    def test_targets_and_ids(self):
        self.assertEqual(profile('https://www.zhihu.com/people/sample-1/answers'), 'sample-1')
        self.assertEqual(profile(r'https\://www\.zhihu.com/people/test'), 'test')
        self.assertEqual(question('https://www.zhihu.com/question/2100000000000000000?x=1'), '2100000000000000000')
        for bad in ['https://other.invalid/people/name', '../../bad', 'me?x', '']:
            with self.assertRaises(ValueError):
                profile(bad)
        for bad in ['1.0', '-1', 'https://www.zhihu.com/question/1/answer/2', 'https://example.org/question/1']:
            with self.assertRaises(ValueError):
                question(bad)

    def test_config(self):
        cfg = load_config(EXAMPLE)
        for field, value in [('delay', 0), ('limit', True), ('min_votes', -1), ('pages', 201),
                             ('unexpected', 'test'), ('authors', 'user'), ('questions', [12])]:
            with self.assertRaises(ValueError):
                validate({**cfg, field: value})

    def test_context(self):
        item = answer()
        self.assertTrue(eligible(item, 'author-answers', ['alice']))
        self.assertFalse(eligible(item, 'author-answers', ['other']))
        self.assertFalse(eligible(item, 'articles', ['alice']))
        self.assertTrue(eligible(item, 'questions', ['123']))
        self.assertFalse(eligible(item, 'questions', ['23']))
        self.assertTrue(eligible(dict(item, query='阅读'), 'answers', ['阅读']))
        self.assertFalse(eligible(item, 'answers', ['别的关键词']))

    def test_vote_units(self):
        entry = dict(url='https://www.zhihu.com/question/1/answer/2', title='问题', body='测试', author='匿名用户')
        self.assertEqual(parse(dict(entry, display='1.2万'))['votes'], 12000)
        self.assertEqual(parse(dict(entry, display='1,230'))['votes'], 1230)
        with self.assertRaises(ValueError):
            parse(dict(entry, display='1万', votes=1))

    def test_resume_exact_duplicates(self):
        self.assertTrue(self.store.save(answer()))
        reopened = Store(self.folder)
        self.assertFalse(reopened.save(answer(body='修改过，但链接一样')))
        self.assertFalse(reopened.save(answer('222', body='适合 阅读的\n笔记')))
        self.assertEqual(len(list(reopened.records())), 1)

    def test_search(self):
        rows = [answer(), answer('222', body='阅读 Python', author='乙', votes=500)]
        self.assertEqual(select(rows, contains='pYThOn')[0]['author'], '乙')
        self.assertEqual(select(rows, exclude='Python', author='甲'), [rows[0]])
        self.assertEqual(select(rows, min_votes=400), [rows[1]])
        self.assertEqual(select(rows, kind='article'), [])
        self.assertEqual(select(rows, min_chars=200), [])

    def test_export_offline_and_split(self):
        for index in range(1, 9):
            self.store.save(answer(str(index), str((index + 1) // 2), f'</script><img src=x> ``` {index}'))
        first = export(self.store)
        second = export(self.store)
        self.assertNotEqual(first, second)
        reader = (first / 'reader.html').read_text('utf8')
        self.assertNotIn('</script><img', reader)
        self.assertIn('Content-Security-Policy', reader)
        records = [json.loads(line) for line in (first / 'records.jsonl').read_text('utf8').splitlines()]
        self.assertEqual(len(records), 8)
        train, held = [{row['qid'] for row in records if row['split'] == key} for key in ('candidate', 'eval')]
        self.assertTrue(train and held and train.isdisjoint(held))
        self.assertEqual(len(list((first / 'text').glob('*.md'))), 8)
        with zipfile.ZipFile(first.with_suffix('.zip')) as archive:
            self.assertIsNone(archive.testzip())
            for name in archive.namelist():
                self.assertEqual(archive.read(name), (first / name).read_bytes())
        with self.assertRaises(ValueError):
            export(self.store, contains='不存在')

    def test_imported_article_and_answer_different_namespace(self):
        self.store.save(answer())
        self.store.save(parse(dict(url='https://zhuanlan.zhihu.com/p/111', author='甲', title='文章',body='另一条正文')))
        self.assertEqual(len(list(self.store.records())), 2)

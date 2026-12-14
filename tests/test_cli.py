import io
import json
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from zhihutext import cli
from zhihutext.core import EXAMPLE, load_config


class CliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / 'config.json'
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.object(cli, 'ROOT', self.root))
        stack.enter_context(patch.object(cli, 'CONFIG', self.config))
        self.collect = stack.enter_context(patch.object(cli.zhihu, 'collect'))
        self.export = stack.enter_context(patch.object(cli, 'export', return_value=self.root / 'exports'))

    def invoke(self, args, replies=(), expected=0):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output), patch('builtins.input', side_effect=replies):
            self.assertEqual(cli.main(args), expected, output.getvalue())
        return output.getvalue()

    def test_paste_authors_without_setup(self):
        output = self.invoke(['menu'], ['4', 'https://www.zhihu.com/people/author-a author-b',
                                       'author-c，author-a', '', '', 'Y'])
        store, cfg, mode = self.collect.call_args.args
        self.assertEqual((mode, cfg['authors'], cfg['limit']), ('articles', ['author-a', 'author-b', 'author-c'], 3))
        self.assertIn('author-c', output)
        self.assertFalse(self.config.exists())
        self.export.assert_called_once_with(store)

    def test_cancel_before_opening_browser_or_creating_library(self):
        output = self.invoke(['menu'], ['6', '读书 笔记；如何阅读', '', '5', 'n'])
        self.assertIn('读书 笔记', output)
        self.assertIn('如何阅读', output)
        self.assertIn('5 条', output)
        self.collect.assert_not_called()
        self.assertFalse((self.root / 'data').exists())

    def test_reuse_settings_without_writing_changes(self):
        cfg = dict(load_config(EXAMPLE), authors=['author-a'], min_votes=75, limit=12)
        self.config.write_text(json.dumps(cfg), encoding='utf-8')
        self.invoke(['menu'], ['5', '', '6', 'y'])
        self.assertEqual(self.collect.call_args.args[1], dict(cfg, limit=6))
        self.assertEqual(load_config(self.config), cfg)
        self.invoke(['author-answers'])
        self.assertEqual(self.collect.call_args.args[1], cfg)

    def test_preview_only_named_targets(self):
        self.config.write_text(json.dumps(dict(load_config(EXAMPLE), authors=['other'], limit=100)), encoding='utf-8')
        output = self.invoke(['articles', '--target', 'https://www.zhihu.com/people/author-a',
                              '--target', 'author-a', '--target', 'author-b', '--limit', '5', '--dry-run'])
        self.assertEqual(output.count('author-a'), 1)
        self.assertIn('author-b', output)
        self.assertIn('5 篇', output)
        self.assertNotIn('other', output)
        self.collect.assert_not_called()
        self.assertFalse((self.root / 'data').exists())

    def test_question_and_answer_filters(self):
        self.invoke(['questions', '--target', 'https://www.zhihu.com/question/123', '--min-votes', '0',
                     '--min-chars', '300', '--pages', '4'])
        self.assertEqual(self.collect.call_args.args[1], dict(load_config(EXAMPLE), questions=['123'],
                                                               min_votes=0, min_chars=300, pages=4))

    def test_invalid_or_missing_input_stays_offline(self):
        self.invoke(['menu'], ['4', 'https://example.org/people/author-a', '', '3'], expected=1)
        self.invoke(['menu'], ['7', '123', '', '0'], expected=1)
        self.invoke(['articles', '--target', 'author-a', '--limit', '-1'], expected=1)
        self.invoke(['answers'], expected=1)
        self.collect.assert_not_called()
        self.assertFalse((self.root / 'data').exists())

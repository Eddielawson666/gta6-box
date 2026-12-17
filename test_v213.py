"""Network-free integration checks for GTA6 Index 2.13. Run python -B test_v213.py."""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock

import generator as g

BASE = Path(__file__).resolve().parent
URL = 'https://example.org/fixture'
TITLE = 'Offline museum fixture exhibition'
SLUG = 'offline-museum-fixture-exhibition'
KEYWORD = 'GTA 6 offline fixture museum exhibition opening'
GUIDE = 'GTA VI test fixture sorting museum admission tickets'
DISCOVERY = ['discovery', 'gta6_news_keywords']
WRITE = 'gta6_article'


class PilotTests(unittest.TestCase):
    def simulate(self, case, expected, *, publish=False, args=(), failure=False):
        calls = []
        today = datetime.now(timezone.utc).date().isoformat()
        def create(**kw):
            name = kw.get('text', {}).get('format', {}).get('name')
            if not name:
                name = 'discovery' if 'Find substantive' in kw['input'] else 'research'
            calls.append(name)
            output = []
            if name in ('discovery', 'research'):
                output = [{'type': 'web_search_call', 'action': {'type': 'search', 'sources': [
                    {'url': URL, 'title': 'Test museum'}]}}]
                data = f'{today} Test museum reports an offline fixture for a pipeline test. {URL}'
                if case == 'empty':
                    data, output = '', []
                if case == 'unsupported' and name == 'research':
                    data = 'NO_SUPPORTED_ANSWER\nNothing to report'
            elif name == 'gta6_news_keywords':
                row = dict(keyword=KEYWORD, source_id='N1', event_date=today,
                           new_finding='P1', update_pc_release=False)
                if case == 'duplicate':
                    row['keyword'] = g.inventory(articles)[0]['title']
                if case == 'badref':
                    row['new_finding'] = 'P99'
                if case == 'old':
                    row['event_date'] = '2000-01-01'
                if case == 'hub':
                    row['update_pc_release'] = True
                guide = case in ('guide', 'unsupported', 'lower')
                data = json.dumps(dict(news=[] if guide else [row],
                                       evergreen=[GUIDE] if guide or case == 'rumor' else []))
            elif name == WRITE:
                if case == 'error':
                    raise RuntimeError('Synthetic SDK exception')
                draft = dict(publish=True, reason='', title=TITLE, slug=SLUG,
                             meta_description='Offline test fixture only')
                if case == 'guide':
                    draft.update(content_html='<p>Sample text from <a href="source:S1">test museum</a>.</p>',
                                 sources=['S1'], faq=[])
                else:
                    draft.update(coverage='rumor', paragraphs=[
                        dict(text='Test museum reports a simulated fixture.',
                             passage_id='P99' if case == 'invalid' else 'P1')])
                data = json.dumps(draft)
            else:
                raise AssertionError(name)
            return SimpleNamespace(id='local', status='completed', output=output, output_text=data)

        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / 'docs'
            shutil.copytree(BASE / 'docs', docs)
            articles = docs / 'articles'
            summary = Path(tmp) / 'summary'
            def snapshot():
                return {f.relative_to(docs).as_posix(): f.read_bytes()
                        for f in docs.rglob('*') if f.is_file()}
            original = snapshot()
            client = Mock(return_value=SimpleNamespace(responses=SimpleNamespace(create=create)))
            log = io.StringIO()
            env = {'GITHUB_STEP_SUMMARY': str(summary), 'GTA6_PILOT_SUMMARY': 'true',
                   'AMAZON_STORE': 'www.amazon.com', 'AMAZON_TAG': 'gta6index-20'}
            with patch.dict(os.environ, env), patch('socket.socket.connect', side_effect=AssertionError), \
                 patch.dict(sys.modules, {'openai': SimpleNamespace(OpenAI=client)}), \
                 patch.object(g, '__file__', str(Path(tmp) / 'generator.py')), \
                 patch.object(g, 'editorial_facts', return_value=self.registry), \
                 patch.object(sys, 'argv', ['generator.py', '--count', '1', '--output', str(articles), *args]), \
                 redirect_stdout(log), redirect_stderr(log):
                if failure:
                    with self.assertRaises(SystemExit) as exc:
                        g.main()
                    self.assertNotEqual(exc.exception.code, 0)
                else:
                    g.main()
            self.assertEqual(calls, expected, log.getvalue())
            self.assertIsNone(g._SESSION)
            if calls:
                client.assert_called_once_with(max_retries=0)
                self.assertIn(f'SDK requests: {len(calls)}/', summary.read_text())
                self.assertIn(f'New files prepared: {int(publish)}', summary.read_text())
            else:
                client.assert_not_called()
            after = snapshot()
            if not publish:
                self.assertEqual(original.keys(), after.keys())
                self.assertFalse([k for k in original if original[k] != after[k]])
                return
            new_file = 'articles/' + SLUG + '.html'
            self.assertEqual(set(after) - set(original), {new_file})
            self.assertEqual([k for k in original if k not in after], [])
            changed = {k for k in original if original[k] != after[k]}
            self.assertLessEqual(changed, {'articles/.keywords_done', 'index.html',
                                           'all-articles.html', 'sitemap.xml'})
            page = after[new_file].decode()
            self.assertIn(URL, page)
            if case == 'rumor':
                self.assertIn('<h1>Rumor: ' + TITLE, page)
            for name in ('all-articles.html', 'sitemap.xml'):
                self.assertIn(SLUG, after[name].decode())
            self.assertIn((GUIDE if case == 'guide' else KEYWORD), after['articles/.keywords_done'].decode())
            g.check_sitemap(articles, 'gta6-index.com')

    def setUp(self):
        self.registry = g.editorial_facts()

    def test_publication(self):
        self.simulate('rumor', DISCOVERY + [WRITE], publish=True)
        self.simulate('guide', DISCOVERY + ['research', WRITE], publish=True)

    def test_exclusions(self):
        self.simulate('empty', ['discovery'])
        for name in ('duplicate', 'badref', 'old', 'hub'):
            with self.subTest(name=name):
                self.simulate(name, DISCOVERY)
        self.simulate('unsupported', DISCOVERY + ['research'])
        self.simulate('invalid', DISCOVERY + [WRITE])
        self.simulate('error', DISCOVERY + [WRITE], failure=True)

    def test_limits(self):
        self.simulate('lower', DISCOVERY, args=['--max-api-calls', '3'])
        self.simulate('invalid', [], args=['--max-api-calls', '5'], failure=True)
        self.simulate('invalid', [], args=['--max-api-calls', '1'], failure=True)
        fake = Mock()
        fake.responses.create.side_effect = RuntimeError('offline')
        with patch.object(g, '_SESSION', g.SessionStats('offline', 4)):
            for _ in range(4):
                with self.assertRaisesRegex(RuntimeError, 'offline'):
                    g.api_create(fake, 'simulated')
            with self.assertRaises(g.CallLimitReached):
                g.api_create(fake, 'fifth')
            with self.assertRaises(g.CallLimitReached):
                g.research(fake, KEYWORD, response_id='offline')
            self.assertEqual(fake.responses.create.call_count, 4)
            fake.responses.retrieve.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)

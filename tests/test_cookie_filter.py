# -*- encoding: utf-8 -*-
import unittest

from webui.schema import filter_cookie


class CookieFilterTests(unittest.TestCase):
    def test_douyu_keeps_only_core_fields(self):
        raw = (
            'Cookie: _ga=GA1.1.123; Hm_lvt_abc=1; PHPSESSID=xyz; '
            'dy_did=aaa; acf_did=bbb; acf_uid=12345; acf_auth=tok%2F123; '
            'acf_nickname=foo; acf_jwt_token=bar'
        )
        out, info = filter_cookie('斗鱼cookie', raw)
        self.assertEqual(out, 'acf_auth=tok%2F123; acf_did=bbb; dy_did=aaa; acf_uid=12345')
        self.assertEqual(info['before'], 9)
        self.assertEqual(info['after'], 4)
        self.assertEqual(info['kept'], ['acf_auth', 'acf_did', 'dy_did', 'acf_uid'])

    def test_bilibili_case_insensitive_key(self):
        raw = '_uuid=1; SESSDATA=s1; bili_jct=j1; DedeUserID=9; CURRENT_FNVAL=4048'
        out, info = filter_cookie('B站cookie', raw)
        self.assertEqual(out, 'SESSDATA=s1; bili_jct=j1; DedeUserID=9')
        self.assertEqual(info['before'], 5)
        self.assertEqual(info['after'], 3)

    def test_douyin_dedups_and_handles_newlines(self):
        raw = 'ttwid=old\nfoo=bar\nttwid=new; sessionid=sid1; _ga=x'
        out, info = filter_cookie('抖音cookie', raw)
        self.assertEqual(out, 'ttwid=new; sessionid=sid1')
        self.assertEqual(info['before'], 4)
        self.assertEqual(info['after'], 2)

    def test_fallback_when_no_whitelist_match(self):
        raw = 'unknown_a=1; unknown_b=2'
        out, info = filter_cookie('斗鱼cookie', raw)
        self.assertEqual(out, 'unknown_a=1; unknown_b=2')
        self.assertIsNone(info)

    def test_empty_input(self):
        out, info = filter_cookie('斗鱼cookie', '   ')
        self.assertEqual(out, '')
        self.assertIsNone(info)


if __name__ == '__main__':
    unittest.main()

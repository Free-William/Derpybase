import io
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import Mock, patch

import publish_tableau as p


class PublishBounds(unittest.TestCase):
    def test_pub01(self):
        answer = b'<r xmlns="http://tableau.com/api"><restApiVersion>invalid</restApiVersion></r>'
        with self.assertRaises(p.TableauError):
            p.Client("https://example.invalid", "", opener=Mock(return_value=io.BytesIO(answer))).negotiate()

    def test_pub02(self):
        client = p.Client("https://example.invalid", "")
        handlers = client.open.__self__.handlers
        redirects = [h for h in handlers if isinstance(h, urllib.request.HTTPRedirectHandler)]
        self.assertEqual(len(redirects), 1)
        self.assertIsNone(redirects[0].redirect_request(None, None, 302, "", {}, "https://example.invalid"))

    def test_pub03(self):
        for name in ("bad\nname", "bad\rname"):
            with self.assertRaises(p.TableauError):
                p.multipart("", "file", name, b"")

    def test_pub04(self):
        with patch.object(p, "Client") as cls:
            c = cls.return_value
            c.project_id.side_effect = p.TableauError("primary")
            c.sign_out.side_effect = p.TableauError("cleanup")
            with self.assertRaisesRegex(p.TableauError, "primary") as cm:
                p.run("https://example.invalid", "", "p", [], env=dict(TABLEAU_PAT_NAME="test", TABLEAU_PAT_SECRET="test"))
            self.assertEqual(cm.exception.receipt["published"], [])

    def test_pub05(self):
        c = p.Client("https://example.invalid", "")
        c._req = Mock(return_value=p.ET.fromstring('<r xmlns="http://tableau.com/api"><credentials token="test"/></r>'))
        with self.assertRaises(p.TableauError):
            c.sign_in("", "")
        c._req.return_value = p.ET.fromstring('<r xmlns="http://tableau.com/api"><workbook id="w"/></r>')
        with self.assertRaises(p.TableauError):
            c.publish(dict(kind="workbook", name="w", file=__file__, overwrite=False), "p")

    def test_pub06(self):
        with self.assertRaises(p.TableauError):
            p.run("http://example.invalid", "", "", [], dry_run=True, allow_insecure=True)

    def test_pub07(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d, "a.twb")
            f.write_text('<workbook><connection class="sqlproxy"/><connection class="postgres"/></workbook>')
            self.assertTrue(p.embeds_own_connection(str(f)))
            f.write_text("<workbook/>")
            self.assertFalse(p.embeds_own_connection(str(f)))

    def test_pub08(self):
        c = p.Client("https://example.invalid", "")
        c._req = Mock(return_value=p.ET.fromstring('<r xmlns="http://tableau.com/api"><pagination totalAvailable="2"/></r>'))
        with self.assertRaises(p.TableauError):
            c.project_id("///")
        c.projects()
        c._req.assert_called_once()
        with self.assertRaises(p.TableauError):
            p._x("bad\x01")

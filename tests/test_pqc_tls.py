import importlib.util
import re
import ssl
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

spec = importlib.util.spec_from_file_location("check_pqc_tls", ROOT / "scripts" / "check_pqc_tls.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class OpenSSLVersionTests(unittest.TestCase):
    def test_accepts_35_and_newer(self):
        self.assertTrue(check.openssl_ok((3, 5, 0, 0, 0), "OpenSSL 3.5.0 8 Apr 2025"))
        self.assertTrue(check.openssl_ok((3, 6, 0, 3, 0), "OpenSSL 3.6.3"))
        self.assertTrue(check.openssl_ok((4, 1, 0, 0, 0), "OpenSSL 4.1.0"))

    def test_rejects_older_openssl(self):
        self.assertFalse(check.openssl_ok((3, 0, 15, 0, 0), "OpenSSL 3.0.15 3 Sep 2024"))
        self.assertFalse(check.openssl_ok((3, 4, 9, 0, 0), "OpenSSL 3.4.9"))

    def test_rejects_libressl(self):
        # macOS system Python links LibreSSL, whose version numbers are not comparable.
        self.assertFalse(check.openssl_ok((3, 9, 2, 0, 0), "LibreSSL 3.9.2"))

    def test_main_exit_code_matches_runtime(self):
        expected = 0 if check.openssl_ok() else 1
        self.assertEqual(check.main([]), expected)


class ContextTests(unittest.TestCase):
    def test_context_requires_tls13_and_verifies(self):
        ctx = check.make_context()
        self.assertEqual(ctx.minimum_version, ssl.TLSVersion.TLSv1_3)
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)

    def test_default_hosts(self):
        self.assertEqual(check.DEFAULT_HOSTS, ("api.multimail.dev", "api.openai.com"))


class ExampleTransportTests(unittest.TestCase):
    """The examples must leave TLS to the SDK defaults so OpenSSL picks the group."""

    INSECURE = re.compile(
        r"verify\s*=\s*False|CERT_NONE|_create_unverified_context|check_hostname\s*=\s*False"
        r"|set_ciphers|set_ecdh_curve|set_groups|ssl_context|maximum_version"
    )

    def examples(self):
        files = sorted((ROOT / "examples").glob("*.py"))
        self.assertEqual(len(files), 2)
        return files

    def test_no_insecure_or_custom_tls(self):
        for path in self.examples():
            with self.subTest(path=path.name):
                self.assertIsNone(self.INSECURE.search(path.read_text()))

    def test_no_plain_http_urls(self):
        for path in self.examples():
            with self.subTest(path=path.name):
                self.assertNotRegex(path.read_text(), r"http://")

    def test_any_urls_are_https(self):
        for path in self.examples():
            for url in re.findall(r"[a-z]+://[^\s\"')]+", path.read_text()):
                with self.subTest(path=path.name, url=url):
                    self.assertTrue(url.startswith("https://"))


if __name__ == "__main__":
    unittest.main()

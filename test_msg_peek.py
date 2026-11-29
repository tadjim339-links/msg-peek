import os, subprocess, sys, tempfile, unittest
import msg_peek

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "sample.msg")


class T(unittest.TestCase):
    def test_parse_sample(self):
        m = msg_peek.parse_msg(open(SAMPLE, "rb").read())
        self.assertEqual(m["subject"], "Quarterly zq-test note 83417")
        self.assertEqual(m["sender_email"], "sender@example.com")
        self.assertEqual(m["to"], "Test Recipient")
        self.assertIn("made-up test message body 83417", m["body"])

    def test_cli_output(self):
        r = subprocess.run([sys.executable, os.path.join(HERE, "msg_peek.py"), SAMPLE], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("Subject: Quarterly zq-test note 83417", r.stdout)
        self.assertIn("From:    Test Sender <sender@example.com>", r.stdout)

    def test_json(self):
        r = subprocess.run([sys.executable, os.path.join(HERE, "msg_peek.py"), SAMPLE, "--json"], capture_output=True, text=True)
        self.assertIn('"subject"', r.stdout)

    def test_rejects_non_msg(self):
        with tempfile.NamedTemporaryFile(suffix=".msg", delete=False) as f:
            f.write(b"hello, not a msg")
        try:
            r = subprocess.run([sys.executable, os.path.join(HERE, "msg_peek.py"), f.name], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("not an OLE2", r.stderr)
        finally:
            os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()

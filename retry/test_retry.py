import unittest
from retry import classify, classify_message, retry, RetryAborted, TransientError

class RetryWorkflowTest(unittest.TestCase):
    def test_case_insensitive_markers(self):
        self.assertEqual(classify_message("Timeout after 30s"), "transient")
        self.assertEqual(classify_message("Connection reset by peer"), "transient")
        self.assertEqual(classify_message("HTTP 403 Forbidden"), "permanent")
    def test_plain_oserror_permanent(self):
        self.assertEqual(classify(PermissionError("denied")), "permanent")
        self.assertEqual(classify(FileNotFoundError("missing")), "permanent")
        self.assertEqual(classify(ConnectionError("down")), "transient")
        self.assertEqual(classify(TimeoutError()), "transient")
    def test_approval_revoked_during_backoff_stops_retry(self):
        calls=[]; approved=[True]
        def fn(attempt,key):
            calls.append(attempt); raise TransientError("blip")
        def fake_sleep(_): approved[0]=False
        with self.assertRaises(RetryAborted):
            retry(fn, approval_check=lambda: approved[0], sleep=fake_sleep, rng=type("R",(),{"uniform":lambda s,a,b:0})())
        self.assertEqual(calls,[1])
if __name__=="__main__": unittest.main()

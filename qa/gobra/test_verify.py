import unittest
from verify import accepted

class VerifyTests(unittest.TestCase):
    def test_exact_semantic_rejection(self):
        self.assertTrue(accepted('invalid-invariant',1,'Error at: </input/invalid-invariant.gobra:5:15> Loop invariant might not be preserved.\nAssertion i <= 2 might not hold.\nGobra found 1 error.'))
        self.assertTrue(accepted('overflow',1,'Error at: </input/overflow.gobra:5:12> Expression may cause integer overflow.\nGobra found 1 error.'))
        self.assertTrue(accepted('invalid-post',1,'Error at: </input/invalid-post.gobra:4:9> Postcondition might not hold.\nGobra found 1 error.'))
    def test_no_false_success(self):
        self.assertFalse(accepted('overflow',1,'Parser error at overflow.gobra\nGobra found 1 error.'))
        self.assertFalse(accepted('overflow',1,'Gobra found 1 error.'))
        self.assertFalse(accepted('overflow',124,'Expression may cause integer overflow.\nGobra found 1 error.'))
        self.assertFalse(accepted('loops',0,'no verification took place'))
        self.assertFalse(accepted('loops',0,'Gobra found 0 errors.\nThe verification of 1 member timed out.'))
        self.assertFalse(accepted('loops',0,'Gobra found 0 errors.\nterminated abnormally'))
        self.assertTrue(accepted('loops',0,'Gobra found 0 errors.'))

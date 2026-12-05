"""Failure injection for bounded prerequisite acquisition; never real packages."""
import math
import socket
import ssl
import sys
import unittest
import urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from syncscan.reference_download import acquire_reference

class ReferenceDownloadTests(unittest.TestCase):
    def setup_cache(self, results):
        class Cache:
            def __init__(self):self.calls=[];self.now=0;self.sleeps=[]
            def acquire(self,*args,**kwargs):
                self.calls.append((args,kwargs));value=results[len(self.calls)-1]
                if isinstance(value,BaseException):raise value
                return value
            def clock(self):return self.now
            def sleep(self,seconds):self.sleeps.append(seconds);self.now+=seconds
        return Cache()
    def run_cache(self,cache,**kwargs):
        return acquire_reference(cache,'same-reviewed-artifact','same-profile',clock=cache.clock,sleep=cache.sleep,**kwargs)
    def test_actual_timeout_types_retry_same_identity_and_verifier(self):
        result={'state':'acquired-integrity-verified','executed':False};cache=self.setup_cache([urllib.error.URLError(TimeoutError('TLS handshake timed out')),ConnectionResetError('reset'),result])
        self.assertIs(self.run_cache(cache),result);self.assertEqual(cache.sleeps,[1,2]);self.assertEqual(len(cache.calls),3)
        self.assertTrue(all(c[0][:2]==('same-reviewed-artifact','same-profile') for c in cache.calls));self.assertEqual([c[1]['max_seconds'] for c in cache.calls],[90,89,87])
    def test_http_auth_integrity_storage_and_certificates_never_retry(self):
        errors=[urllib.error.HTTPError('https://example.test/',403,'Forbidden',{},None),ValueError('SHA-256 mismatch'),PermissionError('not entitled'),OSError('storage full'),urllib.error.URLError(ssl.SSLCertVerificationError('certificate not trusted'))]
        for error in errors:
            with self.subTest(error=type(error).__name__):
                cache=self.setup_cache([error]);
                with self.assertRaises(type(error)):self.run_cache(cache)
                self.assertEqual(len(cache.calls),1);self.assertFalse(cache.sleeps)
    def test_exhaustion_retains_failure_not_success(self):
        error=TimeoutError('offline');cache=self.setup_cache([error,error,error])
        with self.assertRaises(TimeoutError):self.run_cache(cache)
        self.assertEqual(len(cache.calls),3);self.assertEqual(cache.sleeps,[1,2])
    def test_one_global_deadline_blocks_another_attempt(self):
        cache=self.setup_cache([TimeoutError('TLS timeout')])
        with self.assertRaises(TimeoutError):self.run_cache(cache,max_seconds=1)
        self.assertEqual(len(cache.calls),1);self.assertFalse(cache.sleeps)
    def test_transient_http_and_dns_only(self):
        for error in [urllib.error.HTTPError('https://example.test/',503,'Unavailable',{},None),urllib.error.URLError(socket.gaierror(socket.EAI_AGAIN,'temporary DNS'))]:
            cache=self.setup_cache([error,'verified']);self.assertEqual(self.run_cache(cache),'verified');self.assertEqual(cache.sleeps,[1])
        cache=self.setup_cache([urllib.error.URLError(socket.gaierror(socket.EAI_NONAME,'unknown host'))])
        with self.assertRaises(urllib.error.URLError):self.run_cache(cache)
        self.assertEqual(len(cache.calls),1)
    def test_server_retry_after_is_respected_or_refused(self):
        error=urllib.error.HTTPError('https://example.test/',429,'Rate limited',{'Retry-After':'12'},None)
        cache=self.setup_cache([error,'verified']);self.assertEqual(self.run_cache(cache),'verified');self.assertEqual(cache.sleeps,[12])
        cache=self.setup_cache([error])
        with self.assertRaises(urllib.error.HTTPError):self.run_cache(cache,max_seconds=10)
        self.assertEqual(len(cache.calls),1);self.assertFalse(cache.sleeps)
        dated=urllib.error.HTTPError('https://example.test/',503,'Unavailable',{'Retry-After':'Wed, 01 Jan 2030 00:00:00 GMT'},None)
        cache=self.setup_cache([dated])
        with self.assertRaises(urllib.error.HTTPError):self.run_cache(cache)
        self.assertEqual(len(cache.calls),1)
    def test_offline_verified_reuse_is_one_attempt(self):
        result={'state':'offline-reused','executed':False};cache=self.setup_cache([result]);self.assertIs(self.run_cache(cache),result);self.assertEqual(len(cache.calls),1);self.assertFalse(cache.sleeps)
    def test_invalid_budgets_cannot_start_acquisition(self):
        for budget in [0,-1,True,1801,math.inf,math.nan]:
            cache=self.setup_cache([])
            with self.subTest(budget=budget):
                with self.assertRaises(ValueError):self.run_cache(cache,max_seconds=budget)
                self.assertFalse(cache.calls)
if __name__=='__main__':unittest.main()

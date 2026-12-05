"""Bounded transient-network retries for reviewed development prerequisites.

Each attempt uses the SAME PackageCache authorization, URL/redirect policy,
partial identity, quota and hash verification. No TLS settings are changed.
This is not an alternate package provider or permission to use an unverified file.
"""
import socket
import ssl
import time
import urllib.error


def transient_network_failure(error):
    if isinstance(error, urllib.error.HTTPError):
        return error.code in (408, 429, 500, 502, 503, 504)
    reason = error.reason if isinstance(error, urllib.error.URLError) else error
    if isinstance(reason, ssl.SSLCertVerificationError):
        return False
    if isinstance(reason, (TimeoutError, ConnectionResetError, ConnectionAbortedError)):
        return True
    return isinstance(reason, socket.gaierror) and reason.errno == socket.EAI_AGAIN


def acquire_reference(cache, identifier, profile, progress=lambda *_: None,
                      *, max_seconds=90, clock=time.monotonic, sleep=time.sleep):
    """At most three attempts inside ONE deadline; preserve partial cache data.

    Integrity/authorization/redirect/storage failures are never retried here.
    A failed final attempt remains a failure; nothing executes downloaded data.
    """
    if type(max_seconds) not in (int, float) or not 0 < max_seconds <= 1800:
        raise ValueError('Invalid reference acquisition duration')
    started = clock()
    for attempt in range(3):
        remaining = max_seconds - (clock() - started)
        if remaining <= 0:
            raise TimeoutError('Reference acquisition deadline exceeded')
        try:
            return cache.acquire(identifier, profile, progress, max_seconds=remaining)
        except (OSError, urllib.error.URLError) as error:
            if attempt == 2 or not transient_network_failure(error):
                raise
            remaining = max_seconds - (clock() - started)
            backoff = attempt + 1
            if isinstance(error, urllib.error.HTTPError):
                requested = error.headers.get('Retry-After') if error.headers else None
                if requested is not None:
                    # Do not ignore a server's cadence or guess a dated value.
                    if not requested.isdecimal():
                        raise
                    backoff = max(backoff, int(requested))
            if remaining <= backoff:
                raise
            sleep(backoff)

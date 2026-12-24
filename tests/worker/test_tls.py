"""E4: a rediss:// broker is verified."""

import ssl

from app.worker.celery_app import redis_ssl_options


def test_rediss_requires_a_valid_certificate():
    options = redis_ssl_options("rediss://example.invalid:6379")

    assert options["ssl_cert_reqs"] == ssl.CERT_REQUIRED
    assert options["ssl_ca_certs"].endswith(".pem")


def test_plain_redis_and_unset_get_no_tls_options():
    assert redis_ssl_options("redis://localhost:6379") is None
    assert redis_ssl_options(None) is None

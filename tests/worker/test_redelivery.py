"""On Windows kombu never restores an unacked task by itself (no event loop), so a killed task would be lost."""

from contextlib import nullcontext
from types import SimpleNamespace

from app.worker.celery_app import celery_app, redelivery_check_seconds, restore_unacked


def test_restore_runs_the_brokers_visibility_check():
    calls = []
    qos = SimpleNamespace(restore_visible=lambda **kwargs: calls.append(kwargs))
    app = SimpleNamespace(
        connection_for_read=lambda: nullcontext(SimpleNamespace(default_channel=SimpleNamespace(qos=qos)))
    )

    restore_unacked(app)

    assert calls == [{"interval": 1}]


def test_it_checks_several_times_per_visibility_timeout():
    assert redelivery_check_seconds(1800) == 60
    assert redelivery_check_seconds(30) == 10
    assert redelivery_check_seconds(celery_app.conf.broker_transport_options["visibility_timeout"]) == 60

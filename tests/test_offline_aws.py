"""Offline tests must not depend on the AWS login of the computer they run on (CI has none)."""

import boto3


def test_offline_tests_see_only_placeholder_aws_credentials():
    assert boto3.Session().get_credentials().access_key == "testing"

import os

import pytest


@pytest.fixture(autouse=True)
def fake_aws_credentials():
    """Make sure tests can never reach a real AWS account."""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "ap-south-1"
    yield

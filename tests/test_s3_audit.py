import boto3
from moto import mock_aws

from automation import s3_audit

REGION = "ap-south-1"


def _bucket(s3, name):
    s3.create_bucket(Bucket=name, CreateBucketConfiguration={"LocationConstraint": REGION})


@mock_aws
def test_unprotected_bucket_is_flagged():
    s3 = boto3.client("s3", region_name=REGION)
    _bucket(s3, "plain-bucket")

    finding = s3_audit.audit_buckets(s3)[0]

    assert finding["bucket"] == "plain-bucket"
    assert "no public access block" in finding["issues"]
    assert "versioning is not enabled" in finding["issues"]


@mock_aws
def test_hardened_bucket_has_no_issues():
    s3 = boto3.client("s3", region_name=REGION)
    _bucket(s3, "hardened-bucket")
    s3.put_public_access_block(
        Bucket="hardened-bucket",
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True,
            "IgnorePublicAcls": True,
            "BlockPublicPolicy": True,
            "RestrictPublicBuckets": True,
        },
    )
    s3.put_bucket_versioning(Bucket="hardened-bucket", VersioningConfiguration={"Status": "Enabled"})
    s3.put_bucket_encryption(
        Bucket="hardened-bucket",
        ServerSideEncryptionConfiguration={"Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]},
    )

    finding = s3_audit.audit_buckets(s3)[0]

    assert finding["issues"] == []


@mock_aws
def test_audit_is_read_only():
    s3 = boto3.client("s3", region_name=REGION)
    _bucket(s3, "plain-bucket")

    s3_audit.audit_buckets(s3)

    assert s3.get_bucket_versioning(Bucket="plain-bucket").get("Status") is None

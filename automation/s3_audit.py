"""Read-only audit of S3 buckets: public access block, default encryption, versioning."""
from __future__ import annotations

from botocore.exceptions import ClientError


def audit_buckets(s3) -> list[dict]:
    """Return one finding per bucket: {'bucket': name, 'issues': [...]}. Never changes anything."""
    findings: list[dict] = []
    for bucket in s3.list_buckets()["Buckets"]:
        name = bucket["Name"]
        issues: list[str] = []

        try:
            config = s3.get_public_access_block(Bucket=name)["PublicAccessBlockConfiguration"]
            if not all(config.values()):
                issues.append("public access block is not fully enabled")
        except ClientError as error:
            if error.response["Error"]["Code"] == "NoSuchPublicAccessBlockConfiguration":
                issues.append("no public access block")
            else:
                raise

        try:
            s3.get_bucket_encryption(Bucket=name)
        except ClientError as error:
            if error.response["Error"]["Code"] == "ServerSideEncryptionConfigurationNotFoundError":
                issues.append("no default encryption")
            else:
                raise

        if s3.get_bucket_versioning(Bucket=name).get("Status") != "Enabled":
            issues.append("versioning is not enabled")

        findings.append({"bucket": name, "issues": issues})
    return findings

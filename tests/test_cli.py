import boto3
from moto import mock_aws

from automation.cli import main


@mock_aws
def test_ec2_stop_dry_run_prints_and_exits_zero(capsys):
    ec2 = boto3.client("ec2", region_name="ap-south-1")
    ec2.run_instances(
        ImageId="ami-12345678",
        MinCount=1,
        MaxCount=1,
        TagSpecifications=[{"ResourceType": "instance", "Tags": [{"Key": "Schedule", "Value": "office-hours"}]}],
    )

    code = main(["--region", "ap-south-1", "ec2-stop"])

    out = capsys.readouterr().out
    assert code == 0
    assert "[DRY RUN] 1 instances to stop" in out


@mock_aws
def test_s3_audit_exit_code_is_one_when_findings_exist(capsys):
    s3 = boto3.client("s3", region_name="ap-south-1")
    s3.create_bucket(Bucket="plain-bucket", CreateBucketConfiguration={"LocationConstraint": "ap-south-1"})

    code = main(["--region", "ap-south-1", "s3-audit"])

    assert code == 1
    assert "WARN plain-bucket" in capsys.readouterr().out

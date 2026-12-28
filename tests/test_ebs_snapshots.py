from datetime import UTC, datetime, timedelta

import boto3
from moto import mock_aws

from automation import ebs_snapshots


def _volume(ec2, tagged):
    kwargs = {"AvailabilityZone": "ap-south-1a", "Size": 8}
    if tagged:
        kwargs["TagSpecifications"] = [{"ResourceType": "volume", "Tags": [{"Key": "Backup", "Value": "true"}]}]
    return ec2.create_volume(**kwargs)["VolumeId"]


def _snapshots_of(ec2, volume_ids):
    """Snapshots of the given volumes (moto also ships with many pre-made snapshots, so we filter)."""
    response = ec2.describe_snapshots(OwnerIds=["self"], Filters=[{"Name": "volume-id", "Values": volume_ids}])
    return response["Snapshots"]


def _managed_snapshot_ids(ec2):
    response = ec2.describe_snapshots(OwnerIds=["self"], Filters=[{"Name": "tag:ManagedBy", "Values": ["aws-automation"]}])
    return [snapshot["SnapshotId"] for snapshot in response["Snapshots"]]


@mock_aws
def test_dry_run_creates_no_snapshots():
    ec2 = boto3.client("ec2", region_name="ap-south-1")
    tagged = _volume(ec2, True)

    result = ebs_snapshots.create_snapshots(ec2, apply=False)

    assert result == [tagged]
    assert _snapshots_of(ec2, [tagged]) == []


@mock_aws
def test_apply_snapshots_only_tagged_volumes():
    ec2 = boto3.client("ec2", region_name="ap-south-1")
    tagged = _volume(ec2, True)
    untagged = _volume(ec2, False)

    result = ebs_snapshots.create_snapshots(ec2, apply=True)

    assert len(result) == 1
    assert len(_snapshots_of(ec2, [tagged])) == 1
    assert _snapshots_of(ec2, [untagged]) == []
    tags = {tag["Key"]: tag["Value"] for tag in _snapshots_of(ec2, [tagged])[0]["Tags"]}
    assert tags["ManagedBy"] == "aws-automation"


@mock_aws
def test_prune_deletes_only_old_managed_snapshots():
    ec2 = boto3.client("ec2", region_name="ap-south-1")
    _volume(ec2, True)
    created = ebs_snapshots.create_snapshots(ec2, apply=True)

    # A snapshot that this tool did not create must never be deleted
    foreign_volume = _volume(ec2, False)
    foreign = ec2.create_snapshot(VolumeId=foreign_volume)["SnapshotId"]

    future = datetime.now(UTC) + timedelta(days=30)

    dry = ebs_snapshots.delete_old_snapshots(ec2, days=7, apply=False, now=future)
    assert dry == created
    assert _managed_snapshot_ids(ec2) == created

    deleted = ebs_snapshots.delete_old_snapshots(ec2, days=7, apply=True, now=future)
    assert deleted == created
    assert _managed_snapshot_ids(ec2) == []
    assert [s["SnapshotId"] for s in _snapshots_of(ec2, [foreign_volume])] == [foreign]


@mock_aws
def test_prune_keeps_recent_snapshots():
    ec2 = boto3.client("ec2", region_name="ap-south-1")
    _volume(ec2, True)
    created = ebs_snapshots.create_snapshots(ec2, apply=True)

    assert ebs_snapshots.delete_old_snapshots(ec2, days=7, apply=True) == []
    assert _managed_snapshot_ids(ec2) == created

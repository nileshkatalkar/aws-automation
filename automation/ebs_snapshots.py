"""Back up tagged EBS volumes and clean up old snapshots made by this tool."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

BACKUP_TAG = ("Backup", "true")
MANAGED_TAG = ("ManagedBy", "aws-automation")


def find_volumes(ec2) -> list[str]:
    """Volumes tagged Backup=true."""
    paginator = ec2.get_paginator("describe_volumes")
    ids: list[str] = []
    for page in paginator.paginate(Filters=[{"Name": f"tag:{BACKUP_TAG[0]}", "Values": [BACKUP_TAG[1]]}]):
        ids.extend(volume["VolumeId"] for volume in page["Volumes"])
    return ids


def create_snapshots(ec2, apply: bool = False) -> list[str]:
    """Snapshot every tagged volume. Returns snapshot IDs, or volume IDs in a dry run."""
    results: list[str] = []
    for volume_id in find_volumes(ec2):
        if not apply:
            results.append(volume_id)
            continue
        snapshot = ec2.create_snapshot(
            VolumeId=volume_id,
            Description=f"Automated backup of {volume_id}",
            TagSpecifications=[
                {
                    "ResourceType": "snapshot",
                    "Tags": [
                        {"Key": MANAGED_TAG[0], "Value": MANAGED_TAG[1]},
                        {"Key": "SourceVolume", "Value": volume_id},
                    ],
                }
            ],
        )
        results.append(snapshot["SnapshotId"])
    return results


def delete_old_snapshots(ec2, days: int, apply: bool = False, now: datetime | None = None) -> list[str]:
    """Delete snapshots older than `days` that this tool created (tag ManagedBy=aws-automation)."""
    now = now or datetime.now(UTC)
    cutoff = now - timedelta(days=days)
    paginator = ec2.get_paginator("describe_snapshots")
    old: list[str] = []
    for page in paginator.paginate(
        OwnerIds=["self"],
        Filters=[{"Name": f"tag:{MANAGED_TAG[0]}", "Values": [MANAGED_TAG[1]]}],
    ):
        for snapshot in page["Snapshots"]:
            if snapshot["StartTime"] < cutoff:
                old.append(snapshot["SnapshotId"])
    if apply:
        for snapshot_id in old:
            ec2.delete_snapshot(SnapshotId=snapshot_id)
    return old

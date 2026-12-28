"""Stop or start EC2 instances that carry a schedule tag.

Only instances tagged Schedule=office-hours are touched, so nothing else in the
account can be affected by mistake.
"""
from __future__ import annotations

TAG_KEY = "Schedule"
TAG_VALUE = "office-hours"


def find_instances(ec2, states: list[str], tag_key: str = TAG_KEY, tag_value: str = TAG_VALUE) -> list[str]:
    """Return the IDs of tagged instances that are in one of the given states."""
    paginator = ec2.get_paginator("describe_instances")
    ids: list[str] = []
    for page in paginator.paginate(
        Filters=[
            {"Name": f"tag:{tag_key}", "Values": [tag_value]},
            {"Name": "instance-state-name", "Values": states},
        ]
    ):
        for reservation in page["Reservations"]:
            for instance in reservation["Instances"]:
                ids.append(instance["InstanceId"])
    return ids


def stop_instances(ec2, apply: bool = False) -> list[str]:
    """Stop running tagged instances. Dry run unless apply=True."""
    ids = find_instances(ec2, ["running"])
    if ids and apply:
        ec2.stop_instances(InstanceIds=ids)
    return ids


def start_instances(ec2, apply: bool = False) -> list[str]:
    """Start stopped tagged instances. Dry run unless apply=True."""
    ids = find_instances(ec2, ["stopped"])
    if ids and apply:
        ec2.start_instances(InstanceIds=ids)
    return ids

import boto3
from moto import mock_aws

from automation import ec2_scheduler


def _launch(ec2, tags):
    response = ec2.run_instances(
        ImageId="ami-12345678",
        MinCount=1,
        MaxCount=1,
        TagSpecifications=[{"ResourceType": "instance", "Tags": tags}] if tags else [],
    )
    return response["Instances"][0]["InstanceId"]


def _state(ec2, instance_id):
    reservations = ec2.describe_instances(InstanceIds=[instance_id])["Reservations"]
    return reservations[0]["Instances"][0]["State"]["Name"]


@mock_aws
def test_dry_run_changes_nothing():
    ec2 = boto3.client("ec2", region_name="ap-south-1")
    tagged = _launch(ec2, [{"Key": "Schedule", "Value": "office-hours"}])

    result = ec2_scheduler.stop_instances(ec2, apply=False)

    assert result == [tagged]
    assert _state(ec2, tagged) == "running"


@mock_aws
def test_apply_stops_only_tagged_instances():
    ec2 = boto3.client("ec2", region_name="ap-south-1")
    tagged = _launch(ec2, [{"Key": "Schedule", "Value": "office-hours"}])
    untagged = _launch(ec2, [])
    other_tag = _launch(ec2, [{"Key": "Schedule", "Value": "24x7"}])

    result = ec2_scheduler.stop_instances(ec2, apply=True)

    assert result == [tagged]
    assert _state(ec2, tagged) == "stopped"
    assert _state(ec2, untagged) == "running"
    assert _state(ec2, other_tag) == "running"


@mock_aws
def test_start_brings_back_stopped_tagged_instances():
    ec2 = boto3.client("ec2", region_name="ap-south-1")
    tagged = _launch(ec2, [{"Key": "Schedule", "Value": "office-hours"}])
    ec2_scheduler.stop_instances(ec2, apply=True)

    result = ec2_scheduler.start_instances(ec2, apply=True)

    assert result == [tagged]
    assert _state(ec2, tagged) == "running"


@mock_aws
def test_nothing_to_do_returns_empty_list():
    ec2 = boto3.client("ec2", region_name="ap-south-1")
    assert ec2_scheduler.stop_instances(ec2, apply=True) == []

"""Command-line entry point.

Every command that changes something is a dry run unless you pass --apply.
"""
from __future__ import annotations

import argparse
import sys

import boto3

from automation import ebs_snapshots, ec2_scheduler, s3_audit


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aws-automation", description="Safe AWS automation tools")
    parser.add_argument("--region", default=None, help="AWS region (default: from your AWS configuration)")
    sub = parser.add_subparsers(dest="command", required=True)

    for name, text in (
        ("ec2-stop", "Stop running instances tagged Schedule=office-hours"),
        ("ec2-start", "Start stopped instances tagged Schedule=office-hours"),
        ("snapshots-create", "Snapshot volumes tagged Backup=true"),
    ):
        command = sub.add_parser(name, help=text)
        command.add_argument("--apply", action="store_true", help="actually make the change (default is a dry run)")

    prune = sub.add_parser("snapshots-prune", help="Delete old snapshots created by this tool")
    prune.add_argument("--days", type=int, default=7, help="delete snapshots older than this many days (default 7)")
    prune.add_argument("--apply", action="store_true", help="actually delete (default is a dry run)")

    sub.add_parser("s3-audit", help="Report S3 buckets missing basic protections (read-only)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    mode = "APPLY" if getattr(args, "apply", False) else "DRY RUN"

    if args.command in ("ec2-stop", "ec2-start", "snapshots-create", "snapshots-prune"):
        ec2 = boto3.client("ec2", region_name=args.region)
        if args.command == "ec2-stop":
            result = ec2_scheduler.stop_instances(ec2, apply=args.apply)
            label = "instances to stop"
        elif args.command == "ec2-start":
            result = ec2_scheduler.start_instances(ec2, apply=args.apply)
            label = "instances to start"
        elif args.command == "snapshots-create":
            result = ebs_snapshots.create_snapshots(ec2, apply=args.apply)
            label = "snapshots" if args.apply else "volumes to snapshot"
        else:
            result = ebs_snapshots.delete_old_snapshots(ec2, days=args.days, apply=args.apply)
            label = f"snapshots older than {args.days} days"
        print(f"[{mode}] {len(result)} {label}")
        for item in result:
            print(f"  - {item}")
        return 0

    s3 = boto3.client("s3", region_name=args.region)
    findings = s3_audit.audit_buckets(s3)
    problems = 0
    for finding in findings:
        if finding["issues"]:
            problems += 1
            print(f"WARN {finding['bucket']}: " + "; ".join(finding["issues"]))
        else:
            print(f"OK   {finding['bucket']}")
    print(f"{len(findings)} buckets checked, {problems} with findings")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

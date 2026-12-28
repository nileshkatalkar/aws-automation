#!/usr/bin/env bash
# Prints a table of EC2 instances (name, id, state, type) for one region.
# Usage: ./scripts/ec2_report.sh [region]
set -euo pipefail

REGION="${1:-${AWS_DEFAULT_REGION:-ap-south-1}}"

aws ec2 describe-instances \
  --region "$REGION" \
  --query 'Reservations[].Instances[].{Name:Tags[?Key==`Name`]|[0].Value,Id:InstanceId,State:State.Name,Type:InstanceType}' \
  --output table

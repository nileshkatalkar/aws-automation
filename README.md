# AWS Automation: Safe EC2, EBS, and S3 Tools with Python

Small command-line tools that cut AWS cost and risk: stop and start tagged EC2 instances on a schedule, back up and clean up EBS snapshots, and audit S3 buckets for missing protections. Written in Python with boto3, and fully tested **without an AWS account** by mocking AWS with `moto`.

## Why it is built this way

| Safety rule | How it is enforced |
|-------------|--------------------|
| Nothing changes by accident | Every command is a **dry run** unless you pass `--apply` |
| Only the resources you choose are touched | Instances are selected by tag (`Schedule=office-hours`), volumes by tag (`Backup=true`) |
| Never delete what the tool did not create | Pruning only deletes snapshots tagged `ManagedBy=aws-automation` |
| The audit can never break anything | `s3-audit` is read-only |
| Tests can never reach a real account | A test fixture sets fake credentials, and AWS is mocked |

## What it does

| Command | Purpose | Changes anything? |
|---------|---------|-------------------|
| `ec2-stop` | Stop running instances tagged `Schedule=office-hours` (evenings, weekends) | Only with `--apply` |
| `ec2-start` | Start those instances again | Only with `--apply` |
| `snapshots-create` | Snapshot every volume tagged `Backup=true` | Only with `--apply` |
| `snapshots-prune --days N` | Delete tool-created snapshots older than N days | Only with `--apply` |
| `s3-audit` | Report buckets without a public access block, default encryption, or versioning | Never |

`s3-audit` exits with code `1` when it finds problems, so it can fail a pipeline.

## Project structure

```
aws-automation/
├── automation/
│   ├── ec2_scheduler.py     # Stop / start tagged instances
│   ├── ebs_snapshots.py     # Create and prune snapshots
│   ├── s3_audit.py          # Read-only bucket audit
│   └── cli.py               # Command-line interface (dry run by default)
├── tests/                   # 13 tests using moto (no AWS account needed)
├── scripts/
│   └── ec2_report.sh        # Bash: table of instances via the AWS CLI
├── .github/workflows/ci.yml # Lint and test on every push
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
└── README.md
```

## Run the tests (no AWS account needed)

```bash
python -m venv venv
venv\Scripts\activate            # Linux/macOS: source venv/bin/activate
pip install -r requirements-dev.txt
ruff check .
pytest -v
```

Expected: `13 passed`.

## Use it on a real account

1. Configure the AWS CLI as an IAM user (not root) and check who you are:
   ```bash
   aws configure
   aws sts get-caller-identity
   ```
2. Tag a **test** instance (a free-tier `t3.micro` is enough): key `Schedule`, value `office-hours`.
3. Look first, then act:
   ```bash
   python -m automation.cli ec2-stop              # dry run: lists what would stop
   python -m automation.cli ec2-stop --apply      # actually stops it
   python -m automation.cli ec2-start --apply
   ```
4. Try the others the same way:
   ```bash
   python -m automation.cli snapshots-create
   python -m automation.cli snapshots-prune --days 7
   python -m automation.cli s3-audit
   ```
5. Bash companion (needs the AWS CLI): `./scripts/ec2_report.sh ap-south-1`

Add `--region ap-south-1` before the command if your CLI region is different. Snapshots cost a little storage, so delete test snapshots afterwards, and stop or terminate the test instance when you are done.

## Screenshots

<!-- Save your screenshots in the docs/ folder with these names -->

**Tests passing**

![Tests](docs/tests-passing.png)

**Dry run listing what would be stopped**

![Dry run](docs/dry-run.png)

**Instance stopped with --apply (console showing Stopped)**

![Stopped](docs/instance-stopped.png)

**S3 audit report**

![S3 audit](docs/s3-audit.png)

## What I learned

- Using boto3 clients and paginators, and filtering resources by tag
- Designing automation with a safe default (dry run) and an explicit `--apply`
- Testing cloud code without a cloud account by mocking AWS with moto
- Writing a CLI with `argparse` subcommands and meaningful exit codes
- Linting and testing automatically with GitHub Actions

## Possible improvements

- Run the scheduler automatically: an AWS Lambda function triggered by Amazon EventBridge cron rules, deployed with Terraform
- Send a summary to Slack or email (SNS) after each run
- Add a cost report using the Cost Explorer API
- Extend the S3 audit to check bucket policies and logging
- Use an IAM role with least-privilege permissions for the tool

## Author

**Nilesh Katalkar**
[LinkedIn](https://linkedin.com/in/nilesh-katalkar-984385195/) · [GitHub](https://github.com/nileshkatalkar)

import boto3
from botocore.exceptions import ClientError

_sessions = {}


def get_cross_account_session(account_id, role_name):
    key = f"{account_id}:{role_name}"
    if key in _sessions:
        return _sessions[key]

    role_arn = f"arn:aws:iam::{account_id}:role/{role_name}"
    try:
        creds = boto3.client("sts").assume_role(
            RoleArn=role_arn,
            RoleSessionName="CostOptimizerScan",
        )["Credentials"]
        session = boto3.Session(
            aws_access_key_id=creds["AccessKeyId"],
            aws_secret_access_key=creds["SecretAccessKey"],
            aws_session_token=creds["SessionToken"],
        )
    except ClientError as e:
        # don't let one bad account kill the whole scan
        print(f"assume_role failed for {role_arn}: {e}")
        session = boto3.Session()

    _sessions[key] = session
    return session

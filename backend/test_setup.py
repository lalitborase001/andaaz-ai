import os
import sys

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv
from strands import Agent
from strands.models import BedrockModel

NOVA_PRO_MODEL_ID = "us.amazon.nova-pro-v1:0"


def main() -> int:
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    env_path = os.path.join(backend_dir, ".env")
    load_dotenv(env_path)

    aws_region = os.getenv("AWS_REGION", "us-east-1")
    bucket_name = os.getenv("S3_BUCKET_NAME", "").strip()

    if not bucket_name or bucket_name == "your-bucket-name":
        print(
            "Error: S3_BUCKET_NAME is not configured. Copy .env.example to .env and set your bucket name.",
            file=sys.stderr,
        )
        return 1

    print(f"Checking S3 bucket '{bucket_name}' in region '{aws_region}'...")
    try:
        s3 = boto3.client(
            "s3",
            region_name=aws_region,
            config=Config(retries={"max_attempts": 5, "mode": "adaptive"}),
        )
        s3.head_bucket(Bucket=bucket_name)
        print("S3 check passed.")
    except (ClientError, BotoCoreError) as exc:
        print(f"S3 check failed: {exc}", file=sys.stderr)
        return 1

    print(f"Testing Strands Agent with BedrockModel '{NOVA_PRO_MODEL_ID}'...")
    try:
        model = BedrockModel(
            model_id=NOVA_PRO_MODEL_ID,
            region_name=aws_region,
            max_tokens=128,
            temperature=0.0,
            boto_client_config=Config(retries={"max_attempts": 5, "mode": "adaptive"}),
        )
        agent = Agent(model=model)
        response = agent("Reply with exactly: AndaazAI Bedrock check passed.")
        print(f"Bedrock response: {str(response).strip()}")
        return 0
    except Exception as exc:
        print(f"Bedrock check failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

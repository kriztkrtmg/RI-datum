import json
import os
import subprocess
import sys
from util.logger_config import logger

def lambda_handler(event, context):
    """
    Lambda handler for the Agency Metrics Snapshot Project
    {
        "environment": "dev", "qa", or "prod"
    }
    """
    logger.info(f"Event: {event}")
    env = event.get('environment', os.environ.get('ENV_ARG', 'qa'))
    logger.info(f"Environment: {env}")
    # try:
    #     env = event.get('environment', os.environ.get('ENV_ARG', 'qa'))
    #     cmd = [sys.executable, 'agency_metrics_runner.py', '-env', env]
    #     logger.info(f"Executing command: {cmd}")
    #     result = subprocess.run(
    #         cmd,
    #         capture_output=True,
    #         text=True,
    #         timeout=14*60  # 14 minutes timeout (1 minute buffer for Lambda)
    #     )
    #     print("STDOUT:", result.stdout)
    #     print("STDERR:", result.stderr)
    #     print("Return code:", result.returncode)
    #     if result.returncode == 0:
    #         print("agency_metrics_runner.py completed successfully")
    #         print("STDOUT:", result.stdout)
            
    #         return {
    #             'statusCode': 200,
    #             'body': json.dumps({
    #                 'message': f'Agency Metrics Data extraction and loading completed successfully',
    #                 'environment': env,
    #                 'output': result.stdout
    #             })
    #         }
    #     else:
    #         print("agency_metrics_runner.py failed")
    #         print("STDERR:", result.stderr)
            
    #         return {
    #             'statusCode': 500,
    #             'body': json.dumps({
    #                 'error': f'Agency Metrics Data extraction and loading failed',
    #                 'environment': env,
    #                 'stderr': result.stderr,
    #                 'stdout': result.stdout
    #             })
    #         }
    # except subprocess.TimeoutExpired:
    #     return {
    #         'statusCode': 408,
    #         'body': json.dumps({
    #             'error': 'Process timed out (14 minutes)',
    #             'message': 'Consider processing smaller batches'
    #         })
    #     }
        
    # except Exception as e:
    #     print(f"Lambda handler failed: {str(e)}")
    #     return {
    #         'statusCode': 500,
    #         'body': json.dumps({
    #             'error': str(e),
    #             'process': 'Agency Metrics Data extraction and loading',
    #             'environment': env
    #         })
    #     }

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
    try:
        print(f"Lambda handler started. Event: {json.dumps(event)}")
        env = event.get('environment', os.environ.get('ENV_ARG', 'qa'))
        print(f"Environment: {env}")
        script_dir = os.path.dirname(os.path.abspath(__file__))
        runner_script = os.path.join(script_dir, 'agency_metrics_runner.py')
        cmd = [sys.executable, runner_script, '-env', env]
        print(f"Executing command: {' '.join(cmd)}")
        print(f"Working directory: {script_dir}")
        result = subprocess.run(
            cmd,
            cwd=script_dir,  # Set working directory
            capture_output=True,
            text=True,
            timeout=14*60  # 14 minutes timeout
        )

        print("=" * 50)
        print("STDOUT:")
        print(result.stdout)
        print("=" * 50)
        print("STDERR:")
        print(result.stderr)
        print("=" * 50)
        print(f"Return code: {result.returncode}")

        if result.returncode == 0:
            print("✓ agency_metrics_runner.py completed successfully")
            
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': f'Agency Metrics Data extraction and loading completed successfully',
                    'environment': env,
                    'output': result.stdout,
                    'stderr': result.stderr
                })
            }
        else:
            print("✗ agency_metrics_runner.py failed")
            
            return {
                'statusCode': 500,
                'body': json.dumps({
                    'error': f'Agency Metrics Data extraction and loading failed',
                    'environment': env,
                    'stderr': result.stderr,
                    'stdout': result.stdout,
                    'returncode': result.returncode
                })
            }

    except subprocess.TimeoutExpired:
        return {
            'statusCode': 408,
            'body': json.dumps({
                'error': 'Process timed out (14 minutes)',
                'message': 'Consider processing smaller batches'
            })
        }
        
    except Exception as e:
        print(f"Lambda handler failed: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e),
                'process': 'Agency Metrics Data extraction and loading',
                'environment': env if 'env' in locals() else 'unknown',
            })
        }

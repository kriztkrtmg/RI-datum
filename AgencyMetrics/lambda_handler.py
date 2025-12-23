import json
import os
import subprocess
import sys
from util.logger_config import logger

def lambda_handler(event, context):
    """
    Lambda handler for the Agency Metrics Snapshot Project
    {
        "source_env": "prod", or "qa"
        "destination_env": "prod", or "qa", or "dev"
        "destination_org": "salesforce", or "supabase"
        "test_data_flag": "true", or "false"
    }
    """
    try:
        src_env = event.get('source_env', os.environ.get('SRC_ENV_ARG', 'prod'))
        dest_env = event.get('destination_env', os.environ.get('DEST_ENV_ARG', 'dev'))
        dest_org = event.get('destination_org', os.environ.get('DEST_ORG_ARG', 'salesforce'))
        test_data_flag = event.get('test_data_flag', os.environ.get('TEST_DATA_FLAG', 'true'))
        script_dir = os.path.dirname(os.path.abspath(__file__))
        runner_script = os.path.join(script_dir, 'agency_metrics_runner.py')
        cmd = [sys.executable, runner_script, '-src_env', src_env, '-dest_env', dest_env, '-dest_org', dest_org, '-test', test_data_flag]
        print(f"Executing command: {' '.join(cmd)}")

        result = subprocess.run(
            cmd,
            cwd=script_dir,
            capture_output=True,
            text=True,
            timeout=14*60  # 14 minutes timeout
        )

        if result.returncode == 0:
            print("✓ agency_metrics_runner.py completed successfully")
            
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': f'Agency Metrics Data extraction and loading completed successfully',
                    'source_env': src_env,
                    'destination_env': dest_env,
                    'destination_org': dest_org,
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
                    'source_env': src_env,
                    'destination_env': dest_env,
                    'destination_org': dest_org,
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
                'source_env': src_env if 'src_env' in locals() else 'unknown',
                'destination_env': dest_env if 'dest_env' in locals() else 'unknown',
                'destination_org': dest_org if 'dest_org' in locals() else 'unknown',
            })
        }

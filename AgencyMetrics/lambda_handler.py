import json
import os
import subprocess
import sys
import time
from util.logger_config import logger
from Loader.s3_loader import SnsNotifier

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
    start_time = time.time()
    sns_notifier = SnsNotifier()
    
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

        execution_time = f"{time.time() - start_time:.2f} seconds"

        if result.returncode == 0:
            print("✓ agency_metrics_runner.py completed successfully")
            
            # Note: SNS notification is already sent by agency_metrics_runner.py
            # This is just a backup/confirmation from Lambda
            logger.info(f"Lambda execution completed in {execution_time}")
            
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': f'Agency Metrics Data extraction and loading completed successfully',
                    'source_env': src_env,
                    'destination_env': dest_env,
                    'destination_org': dest_org,
                    'execution_time': execution_time,
                    'output': result.stdout,
                    'stderr': result.stderr
                })
            }
        else:
            print("✗ agency_metrics_runner.py failed")
            
            # Send failure notification from Lambda (backup if runner didn't send it)
            try:
                sns_notifier.send_notification(
                    status='failure',
                    error_message=f'Runner failed with return code {result.returncode}',
                    traceback_str=f"STDERR:\n{result.stderr}\n\nSTDOUT:\n{result.stdout}",
                    output_folder=None
                )
            except Exception as sns_error:
                logger.error(f"Failed to send SNS notification: {sns_error}")
            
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

    except subprocess.TimeoutExpired as e:
        # Send timeout notification
        try:
            sns_notifier.send_notification(
                status='failure',
                error_message='Process timed out (14 minutes)',
                traceback_str='Lambda execution exceeded 14 minutes timeout. Consider processing smaller batches.',
                output_folder=None
            )
        except Exception as sns_error:
            logger.error(f"Failed to send SNS notification: {sns_error}")
        
        return {
            'statusCode': 408,
            'body': json.dumps({
                'error': 'Process timed out (14 minutes)',
                'message': 'Consider processing smaller batches'
            })
        }
        
    except Exception as e:
        print(f"Lambda handler failed: {str(e)}")
        
        # Send failure notification
        try:
            import traceback
            sns_notifier.send_notification(
                status='failure',
                error_message=str(e),
                traceback_str=traceback.format_exc(),
                output_folder=None
            )
        except Exception as sns_error:
            logger.error(f"Failed to send SNS notification: {sns_error}")
        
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

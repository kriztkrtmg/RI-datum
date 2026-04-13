import json
import os
import subprocess
import sys
import threading
from util.logger_config import logger


def _stream_pipe(pipe, collected: list, prefix: str = "") -> None:
    """
    Read lines from *pipe* and:
      - print them immediately to Lambda's stdout → CloudWatch (flushed)
      - append to *collected* for inclusion in the return body

    Runs on a background thread so stdout and stderr are drained concurrently,
    preventing the subprocess from blocking when its pipe buffers fill up.
    """
    try:
        for line in pipe:
            print(f"{prefix}{line}", end="", flush=True)
            collected.append(line)
    except Exception:
        pass  # pipe closed cleanly


def lambda_handler(event, context):
    """
    Lambda handler for the Agency Metrics Snapshot Project.

    Expected event payload:
        {
            "source_env":      "prod" | "qa",
            "destination_env": "prod" | "qa" | "dev",
            "destination_org": "salesforce" | "supabase",
            "test_data_flag":  "true" | "false"
        }

    NOTE: the runner subprocess is launched with stdout/stderr streamed
    directly to this process's stdout so that every log line appears in
    CloudWatch in real time.  capture_output=True must NOT be used here —
    it would swallow all runner output and make CloudWatch useless.
    """
    src_env = dest_env = dest_org = test_data_flag = "unknown"

    try:
        src_env        = event.get('source_env',      os.environ.get('SRC_ENV_ARG',     'prod'))
        dest_env       = event.get('destination_env', os.environ.get('DEST_ENV_ARG',    'dev'))
        dest_org       = event.get('destination_org', os.environ.get('DEST_ORG_ARG',    'salesforce'))
        test_data_flag = event.get('test_data_flag',  os.environ.get('TEST_DATA_FLAG',  'true'))

        script_dir    = os.path.dirname(os.path.abspath(__file__))
        runner_script = os.path.join(script_dir, 'agency_metrics_runner.py')

        cmd = [
            sys.executable, runner_script,
            '-src_env',  src_env,
            '-dest_env', dest_env,
            '-dest_org', dest_org,
            '-test',     test_data_flag,
        ]

        print(f"Executing command: {' '.join(cmd)}", flush=True)

        # -------------------------------------------------------------------
        # Launch the runner as a subprocess.
        #
        # We use Popen + background threads instead of subprocess.run() with
        # capture_output=True so that output is forwarded to CloudWatch line-
        # by-line in real time.  capture_output=True buffers everything and
        # only releases it after the process exits — making live debugging
        # impossible and risking log loss on Lambda container recycling.
        # -------------------------------------------------------------------
        stdout_lines: list = []
        stderr_lines: list = []

        proc = subprocess.Popen(
            cmd,
            cwd=script_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,          # line-buffered
        )

        stdout_thread = threading.Thread(
            target=_stream_pipe,
            args=(proc.stdout, stdout_lines, ""),
            daemon=True,
        )
        stderr_thread = threading.Thread(
            target=_stream_pipe,
            args=(proc.stderr, stderr_lines, "[STDERR] "),
            daemon=True,
        )
        stdout_thread.start()
        stderr_thread.start()

        try:
            proc.wait(timeout=14 * 60)  # 14-minute hard limit
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout_thread.join(timeout=5)
            stderr_thread.join(timeout=5)
            print("✗ agency_metrics_runner.py timed out after 14 minutes", flush=True)
            return {
                'statusCode': 408,
                'body': json.dumps({
                    'error':   'Process timed out (14 minutes)',
                    'message': 'Consider processing smaller batches',
                })
            }

        stdout_thread.join(timeout=10)
        stderr_thread.join(timeout=10)

        stdout_text = "".join(stdout_lines)
        stderr_text = "".join(stderr_lines)

        if proc.returncode == 0:
            print("✓ agency_metrics_runner.py completed successfully", flush=True)
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message':         'Agency Metrics Data extraction and loading completed successfully',
                    'source_env':      src_env,
                    'destination_env': dest_env,
                    'destination_org': dest_org,
                })
            }
        else:
            print(f"✗ agency_metrics_runner.py failed (returncode={proc.returncode})", flush=True)
            # Emit last 50 stderr lines to CloudWatch so the failure reason is
            # immediately visible without needing to parse the response body.
            tail_lines = stderr_lines[-50:] if stderr_lines else stdout_lines[-50:]
            if tail_lines:
                print("--- RUNNER TAIL OUTPUT (last 50 lines) ---", flush=True)
                for line in tail_lines:
                    print(line, end="", flush=True)
                print("--- END TAIL OUTPUT ---", flush=True)

            return {
                'statusCode': 500,
                'body': json.dumps({
                    'error':           'Agency Metrics Data extraction and loading failed',
                    'returncode':      proc.returncode,
                    'source_env':      src_env,
                    'destination_env': dest_env,
                    'destination_org': dest_org,
                })
            }

    except Exception as e:
        print(f"Lambda handler failed: {type(e).__name__}: {e}", flush=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error':           str(e),
                'process':         'Agency Metrics Data extraction and loading',
                'source_env':      src_env,
                'destination_env': dest_env,
                'destination_org': dest_org,
            })
        }

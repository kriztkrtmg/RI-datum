import json
import os
import subprocess
import sys
import threading


def _stream_pipe(pipe, collected: list, prefix: str = "") -> None:
    """
    Read lines from *pipe* and:
      - print them immediately to Lambda's stdout -> CloudWatch (flushed)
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
    Lambda handler for the Commission Statement Details sync process.

    Expected event payload:
        {
            "environment":   "prod" | "qa",
            "reset_folders": "y" | "n"
        }

    Both are optional - defaults are prod / y. Payload can come from
    workflow_dispatch, EventBridge, or any other Lambda invoker.

    NOTE: the runner subprocess is launched with stdout/stderr streamed
    directly to this process's stdout so that every log line appears in
    CloudWatch in real time. capture_output=True must NOT be used here -
    it would swallow all runner output and make CloudWatch useless.
    """
    environment = reset_folders = "unknown"

    try:
        environment   = event.get('environment',   os.environ.get('ENV_ARG',   'prod'))
        reset_folders = event.get('reset_folders', os.environ.get('RESET_ARG', 'y'))

        script_dir    = os.path.dirname(os.path.abspath(__file__))
        runner_script = os.path.join(script_dir, 'csd_for_pipeline_run_v4.py')

        cmd = [
            sys.executable, runner_script,
            '-env',   environment,
            '-reset', reset_folders,
        ]

        print(f"Executing command: {' '.join(cmd)}", flush=True)

        # WORK_DIR redirects the script's src_renamed_cols/ and output/ folders
        # into /tmp (the only writable path in Lambda).
        runner_env = {**os.environ, 'WORK_DIR': '/tmp'}

        stdout_lines: list = []
        stderr_lines: list = []

        proc = subprocess.Popen(
            cmd,
            cwd=script_dir,
            env=runner_env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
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
            print("x csd_for_pipeline_run_v4.py timed out after 14 minutes", flush=True)
            return {
                'statusCode': 408,
                'body': json.dumps({
                    'error':   'Process timed out (14 minutes)',
                    'message': 'Consider processing smaller batches',
                })
            }

        stdout_thread.join(timeout=10)
        stderr_thread.join(timeout=10)

        if proc.returncode == 0:
            print("Commission Statement Details sync completed successfully", flush=True)
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message':       'Commission Statement Details sync completed successfully',
                    'environment':   environment,
                    'reset_folders': reset_folders,
                })
            }

        print(f"x csd_for_pipeline_run_v4.py failed (returncode={proc.returncode})", flush=True)
        tail_lines = stderr_lines[-50:] if stderr_lines else stdout_lines[-50:]
        if tail_lines:
            print("--- RUNNER TAIL OUTPUT (last 50 lines) ---", flush=True)
            for line in tail_lines:
                print(line, end="", flush=True)
            print("--- END TAIL OUTPUT ---", flush=True)

        return {
            'statusCode': 500,
            'body': json.dumps({
                'error':         'Commission Statement Details sync failed',
                'returncode':    proc.returncode,
                'environment':   environment,
                'reset_folders': reset_folders,
            })
        }

    except Exception as e:
        print(f"Lambda handler failed: {type(e).__name__}: {e}", flush=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error':         str(e),
                'process':       'Commission Statement Details sync',
                'environment':   environment,
                'reset_folders': reset_folders,
            })
        }

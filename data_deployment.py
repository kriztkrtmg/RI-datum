import os
import sys
import shutil
import argparse
import subprocess
from zipfile import ZipFile
from dotenv import load_dotenv
load_dotenv()

parser = argparse.ArgumentParser(description="Data deployment in specified environment")
parser.add_argument('--deployment_environment', '-deploy', help="Select environment", choices=["non_prod", "prod"])

_args = parser.parse_args()
deploy_env = _args.deployment_environment

file_location = os.getenv(f'{deploy_env}_s3_file_location')
root_dir = os.path.dirname(os.path.realpath(__file__))
zip_file_path = os.path.join(root_dir, 'datum.zip')
unzipped_file_path = os.path.join(root_dir, 'unzipped')
deploy_command_file_path = os.path.join(unzipped_file_path, 'scripts', 'deploy.sh')
env_file_path = os.path.join(unzipped_file_path, '.env')

err_msg = f"""
Failed to download datum.zip file from {file_location}.
Please download manually and store in {zip_file_path} location
"""

def setup_requirements():
    if os.path.exists(unzipped_file_path):
        shutil.rmtree(unzipped_file_path)
    if not os.path.exists(zip_file_path):
        try:
            subprocess.run(['aws', 's3', 'cp', file_location, zip_file_path, '--profile', deploy_env])
        except Exception as err:
            sys.exit(err_msg)
    if os.path.exists(zip_file_path):
        with ZipFile(zip_file_path, 'r') as zip_ref:
            zip_ref.extractall(unzipped_file_path)
    else:
        sys.exit(err_msg)

def generate_command():
    with open(deploy_command_file_path, 'r') as bash_script:
        bash_content = bash_script.read()
        if "deploy_configurations.py" in bash_content:
                script_name = "deploy_configurations.py"
        elif "pl_schema_generator.py" in bash_content:
            script_name = "pl_schema_generator.py"
        script_arguments = bash_content.split(script_name, 1)[1]
        return script_name, script_arguments

def generate_env(script_arguments):
    if "prod" in script_arguments:
        connection_str = os.getenv('PROD_CONNECTION')
    else:
        connection_str = os.getenv('NON_PROD_CONNECTION')
    with open(env_file_path, 'w') as env_file:
        env_file.write(f"LOCAL_MONGO = \"{connection_str}\"\n")

def run_deploy_script(script_name, script_arguments):
    script_path = os.path.join(unzipped_file_path, script_name)
    try:
        subprocess.run(["python3", script_path] + script_arguments.split())
    except Exception as err:
        print(f"Error running deployment script: {err}")
        return False
    return True

if __name__ == "__main__":
    setup_requirements()
    script_name, script_arguments = generate_command()
    generate_env(script_arguments)
    run_deploy_script(script_name, script_arguments)
    shutil.rmtree(unzipped_file_path)
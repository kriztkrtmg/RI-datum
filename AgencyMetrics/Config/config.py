import os
from dotenv import load_dotenv

load_dotenv()

SF_ENVIRONMENT = os.getenv('SF_ENVIRONMENT', 'qa').lower()

# Get Salesforce credentials from environment variables based on environment
env_prefix = SF_ENVIRONMENT.upper()
SF_USERNAME = os.getenv(f'SF_{env_prefix}_USERNAME')
SF_PASSWORD = os.getenv(f'SF_{env_prefix}_PASSWORD')
SF_SECURITY_TOKEN = os.getenv(f'SF_{env_prefix}_SECURITY_TOKEN', '')
SF_DOMAIN = os.getenv(f'SF_{env_prefix}_DOMAIN', 'login' if SF_ENVIRONMENT == 'prod' else 'test')

if not SF_USERNAME or not SF_PASSWORD:
    raise ValueError(
        f"Missing Salesforce credentials for environment '{SF_ENVIRONMENT}'. "
        f"Please set SF_{env_prefix}_USERNAME, SF_{env_prefix}_PASSWORD, "
        f"SF_{env_prefix}_SECURITY_TOKEN, and SF_{env_prefix}_DOMAIN in .env file"
    )


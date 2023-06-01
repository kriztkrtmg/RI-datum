#Importing modules
import requests
from util.config import logger, API_VERSION, token_url, cache_config, prod_header_info, \
    prod_payload, non_prod_header_info, non_prod_payload

TIME_OUT = 30

def get_token(url, header_info, payload):
    """Gnerate token based on environment

    Args:
        url (string): url to generate token
        header_info (dict): authorization for headers
        payload (dict): authentication for data

    Returns:
        string|None: Returns string token if success else returns None
    """
    try:
        response = requests.post(url=url, headers=header_info, data=payload, timeout=TIME_OUT)
        if response.status_code == 200:
            json_response = response.json()
            return json_response.get('access_token')
        return None
    except requests.Timeout:
        logger.info("Token request timed out. Please try again later.")
    except requests.RequestException as exe:
        logger.info(f"An error occurred while generating token: {exe}")

def refresh_cache(env_url, api_version, token, env):
    """Refreshing the cache

    Args:
        env_url (string): cache refresh base url per env
        api_version (string): integer convertible string value
        token (string): token received from get_token function
        env (string): value got from argument.environment
    """
    refresh_url = f"https://{env_url}/prism/api/v{api_version}/admin/cache/refresh/"
    header_info = {
        "Authorization": f"Bearer {token}"
    }
    try:
        response = requests.get(refresh_url, headers=header_info, timeout=TIME_OUT)
        if response.status_code == 200:
            logger.info(f"Cache Refreshed for {env} enviroment successfully.")
        else:
            logger.info(f"Cache refresh failed for {env} environment. \
                        Status code: {response.status_code}")
    except requests.Timeout:
        logger.info("Cache refresh timed out. Please try again later.")
    except requests.RequestException as exe:
        logger.info(f"An error occurred while refreshing cache: {exe}")

def process_cache_refresh(env):
    """Proceed to refresh cache after data configuration deployment

    Args:
        env (string): value got from argument.environment
    """
    if env == "prod":
        token = get_token(token_url.get("prod"), prod_header_info, prod_payload)
    else:
        token = get_token(token_url.get("non_prod"), non_prod_header_info, non_prod_payload)
    if token is not None:
        logger.info(f"Token generated successfully for {env} environment.")
        refresh_cache(cache_config.get(env), API_VERSION, token, env)
    else:
        logger.info(f"Failed to generate token for {env} environment.")

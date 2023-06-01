import sys
import logging

class SGException(Exception):
    '''Raise if anything is wrong '''
    def __init__(self, message, scope, *args, error=Exception):
        self.message = message
        self.scope = scope
        self.error = error
        super(SGException, self).__init__(message, scope, *args)

logging.basicConfig(stream=sys.stdout,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%d-%b-%y %H:%M:%S',
                    level=logging.INFO)
logger = logging.getLogger(__name__)
logger.info('Logger Setup Completed')

API_VERSION = "2"
token_url = {
        "prod": "https://auth.renegadeinsurance.com/realms/master/protocol/openid-connect/token/",
        "non_prod": "https://uat.sf.auth.renegadeinsurance.com/realms/master/protocol/openid-connect/token/"
    }
cache_config = {
    "dev" : f"dev.api.v{API_VERSION}.renegadeinsurance.com",
    "qa" : f"qa.api.v{API_VERSION}.renegadeinsurance.com",
    "uat" : f"uat.api.v{API_VERSION}.renegadeinsurance.com",
    "prod" : "api.renegadeinsurance.com"
}
prod_header_info = {
    "Content-Type": "application/x-www-form-urlencoded",
    "Authorization": "Basic cHJvZC5zZi5jbGllbnQ6NGhnN2dJRHBHV01ybVN0bWlZNzNxM0ZmYUJkMHFyRUY=",
    "Cookie": "KEYCLOAK_LOCALE=en; KEYCLOAK_LOCALE=en"
}
prod_payload = {
    "grant_type": "password",
    "username": "prod.sf.user",
    "password": "@sM0FR<ESUS<yO=Y6K.#"
}
non_prod_header_info = {
    "Content-Type": "application/x-www-form-urlencoded",
    "Authorization": "Basic dWF0LnNmLmNsaWVudDpsa09JR0NQSTlCTGZhdHc3OHNEclF1dWxTTDh1M1M3Rg==",
    "Cookie": "KEYCLOAK_LOCALE=en; KEYCLOAK_LOCALE=en"
}
non_prod_payload = {
    "grant_type": "password",
    "username": "uat.sf.user",
    "password": "!yy{W^J7kUF8FwX93st+"
}

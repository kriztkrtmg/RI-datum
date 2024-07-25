from configparser import ConfigParser
from simple_salesforce import Salesforce

def get_connection(config_file_path, org):
    CONFIG = ConfigParser()
    CONFIG.read(config_file_path)
    if org == "prod":
        return Salesforce(username = CONFIG[org]['UN'], password = CONFIG[org]['PW'], security_token = CONFIG[org]['TKN'])
    return Salesforce(username = CONFIG[org]['UN'], password = CONFIG[org]['PW'], security_token = CONFIG[org]['TKN'], domain='test')
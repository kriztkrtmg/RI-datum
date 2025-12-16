import os
from configparser import ConfigParser
from simple_salesforce import Salesforce
from supabase import create_client, Client

class Connector(object):

    def __init__(self, environment):
        
        self.environment = environment
        connector_dir = os.path.dirname(os.path.realpath(__file__))
        root_dir = os.path.dirname(os.path.realpath(connector_dir))
        config_file_path = os.path.join(root_dir, "Config", "agency_config.ini")
        self.config = ConfigParser()
        self.config.read(config_file_path)

        self.salesforce_connector = f"SF-{str(environment).upper()}"
        self.supabase_connector = f"SUPABASE-{str(environment).upper()}"

    def get_salesforce_connector(self):
        username = self.config.get(self.salesforce_connector, "username")
        password = self.config.get(self.salesforce_connector, "password")
        security_token = self.config.get(self.salesforce_connector, "token")
        if self.environment == "prod":
            return Salesforce(
                username=username, password=password, security_token=security_token
            )
        return Salesforce(
            username=username,
            password=password,
            security_token=security_token,
            domain="test",
        )

    def get_supabase_connector(self):
        url = self.config.get(self.supabase_connector, "url")
        key = self.config.get(self.supabase_connector, "key")
        supabase: Client = create_client(url, key)
        return supabase
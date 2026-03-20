import os
from configparser import RawConfigParser
from simple_salesforce import Salesforce
from supabase import create_client, Client

class Connector(object):

    def __init__(self, src_env, dest_env, dest_org):

        connector_dir = os.path.dirname(os.path.realpath(__file__))
        root_dir = os.path.dirname(os.path.realpath(connector_dir))
        config_file_path = os.path.join(root_dir, "Config", "agency_config.ini")
        self.config = RawConfigParser()
        self.config.read(config_file_path)
        
        self.src_env = src_env
        self.dest_env = dest_env
        self.dest_org = dest_org

        # (SF-PROD, SF-QA)
        self.src_connector = f"SF-{str(self.src_env).upper()}"

        if self.dest_org == "salesforce":
            # (SF-PROD, SF-QA, SF-DEV)
            self.dest_connector = f"SF-{str(self.dest_env).upper()}"
        else:
            # (SUPABASE-PROD, SUPABASE-QA, SUPABASE-DEV)
            self.dest_connector = f"SUPABASE-{str(self.dest_env).upper()}"

    def get_salesforce_connector(self, org_env, connector_flag):
        if connector_flag == "source":
            connector = self.src_connector
        else:
            connector = self.dest_connector

        username = self.config.get(connector, "username")
        password = self.config.get(connector, "password")
        security_token = self.config.get(connector, "token")

        if org_env == "prod":
            return Salesforce(
                username=username, password=password, security_token=security_token
            )
        return Salesforce(
            username=username,
            password=password,
            security_token=security_token,
            domain="test",
        )

    def get_supabase_connector(self, org_env):
        url = self.config.get(self.dest_connector, "url")
        key = self.config.get(self.dest_connector, "key")
        supabase: Client = create_client(url, key)
        return supabase
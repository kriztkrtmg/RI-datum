import argparse
from util.logger_config import logger
from Connector.connector import Connector
from Extractor.data_extractor import DataExtractor
from Loader.data_loader import DataLoader
import sys
import traceback

parser = argparse.ArgumentParser(description="Salesforce Agency Metrics Snapshot Project")
parser.add_argument('--environment', '-env', choices=['prod','qa'])
args = parser.parse_args()

if __name__ == "__main__":
    # Connector initialisation for Salesforce and Supabase
    connector = Connector(args.environment)

    # Data extraction from Salesforce
    extractor = DataExtractor(connector.get_salesforce_connector())
    # Currently we have only one SOQL query to extract data from Salesforce
    data_frame = extractor.extract_data()

    # Supabase data loader Class
    loader = DataLoader(connector.get_supabase_connector())
    # Loading data into Supabase - Currently we insert data to policies_history table
    loader.load_data('policies_history', data_frame)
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
    try:
        print("Starting Agency Metrics Runner...", flush=True)
        logger.info("Starting Agency Metrics Runner...")
        
        # Connector initialisation for Salesforce and Supabase
        connector = Connector(args.environment)

        # Data extraction from Salesforce
        extractor = DataExtractor(connector.get_salesforce_connector())
        data_frame = extractor.extract_data()

        # Supabase data loader Class
        loader = DataLoader(connector.get_supabase_connector())

        # Loading data into Supabase
        loader.load_data('policies_history', data_frame)
        print("Data load completed successfully!", flush=True)
    except Exception as e:
        error_msg = f"Error in agency_metrics_runner: {str(e)}"
        print(error_msg, file=sys.stderr, flush=True)
        print(traceback.format_exc(), file=sys.stderr, flush=True)
        logger.error(error_msg)
        logger.error(traceback.format_exc())
        sys.exit(1)
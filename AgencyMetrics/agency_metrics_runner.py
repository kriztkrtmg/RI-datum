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
    # print("Starting Agency Metrics Runner...")
    # logger.info("Starting Agency Metrics Runner...")
    # connector = Connector(args.environment)

    # # Data extraction from Salesforce
    # print("Initializing connector...")
    # extractor = DataExtractor(connector.get_salesforce_connector())
    

    # # Currently we have only one SOQL query to extract data from Salesforce
    # data_frame = extractor.extract_data()
    # print(f"Data extraction completed. Shape: {data_frame.shape}")

    # # Supabase data loader Class
    # print("Starting data load to Supabase...")
    # loader = DataLoader(connector.get_supabase_connector())
    # print("Data load completed successfully!")

    # # Loading data into Supabase - Currently we insert data to policies_history table
    # loader.load_data('policies_history', data_frame)
    try:
        print("Starting Agency Metrics Runner...", flush=True)
        logger.info("Starting Agency Metrics Runner...")
        
        # Connector initialisation for Salesforce and Supabase
        print("Initializing connector...", flush=True)
        connector = Connector(args.environment)

        # Data extraction from Salesforce
        print("Starting data extraction...", flush=True)
        extractor = DataExtractor(connector.get_salesforce_connector())
        data_frame = extractor.extract_data()
        print(f"Data extraction completed. Shape: {data_frame.shape}", flush=True)

        # Supabase data loader Class
        print("Initializing Supabase loader...", flush=True)
        loader = DataLoader(connector.get_supabase_connector())

        # Loading data into Supabase
        print("Starting data load to Supabase...", flush=True)
        loader.load_data('policies_history', data_frame)
        print("Data load completed successfully!", flush=True)
        
    except Exception as e:
        error_msg = f"Error in agency_metrics_runner: {str(e)}"
        print(error_msg, file=sys.stderr, flush=True)
        print(traceback.format_exc(), file=sys.stderr, flush=True)
        logger.error(error_msg)
        logger.error(traceback.format_exc())
        sys.exit(1)
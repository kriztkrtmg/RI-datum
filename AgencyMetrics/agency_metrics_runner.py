import argparse
import pandas as pd
from util.logger_config import logger
from Connector.connector import Connector
from Extractor.data_extractor import DataExtractor
from Transformer.data_transformer import DataTransformer
from Loader.data_loader import DataLoader
from Loader.s3_loader import S3Loader
import sys
import traceback
from datetime import datetime
import os
import time

parser = argparse.ArgumentParser(description="Salesforce Agency Metrics Snapshot Project")
parser.add_argument('--source_env', '-src_env', choices=['prod','qa'], default='prod')
parser.add_argument('--destination_env', '-dest_env', choices=['prod','qa', 'dev'], default='dev')
parser.add_argument('--destination_org', '-dest_org', choices=['salesforce','supabase'], default='salesforce')
parser.add_argument('--test_data_flag', '-test', choices=['true','false'], default='true')

args = parser.parse_args()
src_env, dest_env, dest_org, test_data_flag = args.source_env, args.destination_env, args.destination_org, args.test_data_flag

if __name__ == "__main__":
    start_time = time.time()
    output_folder = None
    
    try:
        logger.info("Starting Agency Metrics Runner...")
        logger.info(f"Source Environment: {src_env}")
        logger.info(f"Destination Environment: {dest_env}")
        logger.info(f"Destination Organization: {dest_org}")
        logger.info(f"Processing Data for Test: {test_data_flag}")
        
        # Connector initialisation for Salesforce and Supabase
        connector = Connector(src_env, dest_env, dest_org)

        # Data Extraction
        extractor = DataExtractor(connector.get_salesforce_connector(src_env, "source"))
        extracted_data = extractor.extract_data()
    
        # Initialize S3Loader and create output folders
        # s3_loader = S3Loader()
        # output_folder, output_folder_extracted, output_folder_transformed = s3_loader.create_output_folders()
        
        # Save extracted data immediately (before transformation)
        # s3_loader.save_extracted_data(extracted_data, output_folder_extracted)
        # s3_loader.upload_folder(output_folder_extracted) 
        # logger.info(f"Extracted data saved to {output_folder_extracted}")
        
        branch_agency_mapper = extractor.get_branch_agency_mapper()
        
        # Data Transformation (if this fails, extracted data is already saved)
        transformer = DataTransformer(dest_org, branch_agency_mapper, test_data_flag)
        transformed_data = transformer.transform_data(extracted_data)

        # Save transformed data only if transformation succeeds
        # s3_loader.save_transformed_data(transformed_data, output_folder_transformed)
        # s3_loader.upload_folder(output_folder_transformed) 
        # logger.info(f"Transformed data saved to {output_folder_transformed}")
        
        # Save transformed data to Excel
        # with pd.ExcelWriter('transformed_data_v2.xlsx') as writer:
        #     for key, df in transformed_data.items():
        #         df.to_excel(writer, sheet_name=key, index=False)

        # Data Loading
        if dest_org == "salesforce":
            loader = DataLoader(connector.get_salesforce_connector(dest_env, "destination"))
        else:
            loader = DataLoader(connector.get_supabase_connector(dest_env))

        loader.load_data(transformed_data, dest_org)
        logger.info("Data load completed successfully!")
    except Exception as e:
        error_msg = f"Error in agency_metrics_runner: {str(e)}"
        traceback_str = traceback.format_exc()
        
        print(error_msg, file=sys.stderr, flush=True)
        print(traceback_str, file=sys.stderr, flush=True)
        logger.error(error_msg)
        logger.error(traceback_str)
        
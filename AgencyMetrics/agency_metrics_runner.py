import argparse
import pandas as pd
from util.logger_config import logger
from Connector.connector import Connector
from Extractor.data_extractor import DataExtractor
from Transformer.data_transformer import DataTransformer
from Loader.data_loader import DataLoader
from Loader.s3_loader import S3Loader, SnsNotifier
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
    
    # Initialize SNS Notifier
    sns_notifier = SnsNotifier()
    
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
    
        # Save and Upload to S3
        s3_loader = S3Loader()
        output_folder, uploaded_files = s3_loader.process_data(extracted_data)
        logger.info(f"Successfully saved and uploaded {len(uploaded_files)} files")
        
        # Calculate execution time
        execution_time = f"{time.time() - start_time:.2f} seconds"
        
        # Send SUCCESS notification
        sns_notifier.send_notification(
            status='success',
            output_folder=output_folder,
            uploaded_files_count=len(uploaded_files),
            execution_time=execution_time
        )
        
        logger.info("Pipeline completed successfully!")
        sys.exit(0)

        branch_agency_mapper = extractor.get_branch_agency_mapper()
        # Data Transformation
        transformer = DataTransformer(dest_org, branch_agency_mapper, test_data_flag)
        transformed_data = transformer.transform_data(extracted_data)
        with pd.ExcelWriter('transformed_data_v2.xlsx') as writer:
            for key, df in transformed_data.items():
                df.to_excel(writer, sheet_name=key, index=False)

        # Data Loading
        # if dest_org == "salesforce":
        #     loader = DataLoader(connector.get_salesforce_connector(dest_env, "destination"))
        # else:
        #     loader = DataLoader(connector.get_supabase_connector(dest_env))

        # loader.load_data(transformed_data, dest_org)
        # logger.info("Data load completed successfully!")
    except Exception as e:
        error_msg = f"Error in agency_metrics_runner: {str(e)}"
        traceback_str = traceback.format_exc()
        
        print(error_msg, file=sys.stderr, flush=True)
        print(traceback_str, file=sys.stderr, flush=True)
        logger.error(error_msg)
        logger.error(traceback_str)
        
        # Send FAILURE notification with zip file
        try:
            sns_notifier.send_notification(
                status='failure',
                error_message=str(e),
                traceback_str=traceback_str,
                output_folder=output_folder
            )
        except Exception as sns_error:
            logger.error(f"Failed to send SNS notification: {sns_error}")
        
        sys.exit(1)
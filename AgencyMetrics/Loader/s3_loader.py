import boto3
import os
import pandas as pd
import shutil
from datetime import datetime, timezone
from util.logger_config import logger


class S3Loader:
    """
    Uploads files and folders to AWS S3 bucket
    """
    
    def __init__(self):
        self.s3_bucket_name = 'ri.data.artifact.prod'
        self.s3_folder = 'agencySnapshot'
        self.s3_client = boto3.client('s3')
    
    def upload_folder(self, local_folder):
        uploaded_files = []
        
        for root, dirs, files in os.walk(local_folder):
            for file in files:
                local_path = os.path.join(root, file)
                relative_path = os.path.relpath(local_path, '.')
                s3_key = os.path.join(self.s3_folder, relative_path).replace('\\', '/')
                
                try:
                    self.s3_client.upload_file(local_path, self.s3_bucket_name, s3_key)
                    uploaded_files.append(s3_key)
                except Exception as e:
                    logger.error(f"Failed to upload {local_path}: {e}")
                    raise e
        
        logger.info(f"Successfully uploaded {len(uploaded_files)} files to S3 bucket: {self.s3_bucket_name}")
        return uploaded_files

    
    def create_output_folders(self):
        """Create timestamped output folders for extracted and transformed data"""
        output_folder = datetime.now(timezone.utc).strftime('%Y-%m-%d_T%H:%M:%S')
        output_folder_extracted = os.path.join(output_folder, 'extracted')
        output_folder_transformed = os.path.join(output_folder, 'transformed')
        os.makedirs(output_folder_extracted, exist_ok=True)
        os.makedirs(output_folder_transformed, exist_ok=True)
        return output_folder, output_folder_extracted, output_folder_transformed

    def save_extracted_data(self, extracted_data, output_folder_extracted):
        """Save extracted data (nested dict structure) to CSV files"""
        for query_registry_key, query_data in extracted_data.items():
            for query_key, df in query_data.items():
                if isinstance(df, pd.DataFrame):
                    csv_filename = f"{query_key}.csv"
                    csv_path = os.path.join(output_folder_extracted, csv_filename)
                    df.to_csv(csv_path, index=False)
        logger.info(f"Saved extracted data to {output_folder_extracted}")

    def save_transformed_data(self, transformed_data, output_folder_transformed):
        """Save transformed data (flat dict structure) to CSV files"""
        for table_name, df in transformed_data.items():
            if isinstance(df, pd.DataFrame):
                csv_filename = f"{table_name}.csv"
                csv_path = os.path.join(output_folder_transformed, csv_filename)
                df.to_csv(csv_path, index=False)
        logger.info(f"Saved transformed data to {output_folder_transformed}")
import boto3
import os
import pandas as pd
import shutil
import zipfile
from datetime import datetime, timezone
from util.logger_config import logger


class S3Loader:
    """
    Uploads files and folders to AWS S3 bucket
    """
    
    def __init__(self, dest_env):
        self.should_upload = True if dest_env == "prod" else False
        self.s3_bucket_name = 'ri.data.artifact.prod'
        self.s3_folder = 'agencySnapshot'
        self.s3_client = boto3.client('s3')
    
    def zip_folder(self, local_folder):
        """Zip the entire output folder and return the zip file path"""
        zip_path = f"{local_folder}.zip"
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(local_folder):
                for file in files:
                    local_path = os.path.join(root, file)
                    arcname = os.path.relpath(local_path, os.path.dirname(local_folder))
                    zipf.write(local_path, arcname)
        logger.info(f"Created zip file: {zip_path}")
        return zip_path
    
    def zip_and_upload_folder(self, output_base):
        if self.should_upload:
            zip_path = self.zip_folder(output_base)
            zip_filename = os.path.basename(zip_path)
            s3_key = f"{self.s3_folder}/{zip_filename}"
            try:
                self.s3_client.upload_file(zip_path, self.s3_bucket_name, s3_key)
                logger.info(f"Successfully uploaded {zip_filename} to s3://{self.s3_bucket_name}/{s3_key}")
            except Exception as e:
                logger.error(f"Failed to upload {zip_path}: {e}")
                raise e
            finally:
                if os.path.exists(zip_path):
                    os.remove(zip_path)
            return s3_key
        return None

    
    def create_output_folders(self):
        if self.should_upload:
            base_tmp_folder = "/tmp"
            """Create timestamped output folders for extracted and transformed data"""
            output_folder = datetime.now(timezone.utc).strftime('%Y-%m-%d_T%H:%M:%S')
            output_base = os.path.join(base_tmp_folder, output_folder)
            output_folder_extracted = os.path.join(output_base, 'extracted')
            output_folder_transformed = os.path.join(output_base, 'transformed')
            os.makedirs(output_folder_extracted, exist_ok=True)
            os.makedirs(output_folder_transformed, exist_ok=True)
            return output_base, output_folder_extracted, output_folder_transformed
        return None, None, None

    def save_extracted_data(self, extracted_data, output_folder_extracted):
        if self.should_upload:
            """Save extracted data (nested dict structure) to CSV files"""
            for query_registry_key, query_data in extracted_data.items():
                for query_key, df in query_data.items():
                    if isinstance(df, pd.DataFrame):
                        csv_filename = f"{query_key}.csv"
                        csv_path = os.path.join(output_folder_extracted, csv_filename)
                        df.to_csv(csv_path, index=False)
            logger.info(f"Saved extracted data to {output_folder_extracted}")
        return None

    def save_transformed_data(self, transformed_data, output_folder_transformed):
        if self.should_upload:
            """Save transformed data (flat dict structure) to CSV files"""
            for table_name, df in transformed_data.items():
                if isinstance(df, pd.DataFrame):
                    csv_filename = f"{table_name}.csv"
                    csv_path = os.path.join(output_folder_transformed, csv_filename)
                    df.to_csv(csv_path, index=False)
            logger.info(f"Saved transformed data to {output_folder_transformed}")
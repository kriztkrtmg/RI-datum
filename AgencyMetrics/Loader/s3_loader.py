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

    
    def process_data(self, extracted_data):
        output_folder = datetime.now(timezone.utc).strftime('%Y-%m-%d_T%H:%M:%S')
        os.makedirs(output_folder, exist_ok=True)

        for query_registry_key, query_data in extracted_data.items():
            for query_key, df in query_data.items():
                if isinstance(df, pd.DataFrame):
                    csv_filename = f"{query_key}.csv"
                    csv_path = os.path.join(output_folder, csv_filename)
                    df.to_csv(csv_path, index=False)
                    

    
        logger.info(f"Uploading {output_folder} to S3 bucket: {self.s3_bucket_name}/{self.s3_folder}")
        uploaded_files = self.upload_folder(output_folder)
        logger.info("S3 upload completed successfully!")
        return output_folder, uploaded_files


class SnsNotifier:
    """
    Send SNS notifications for success/failure of data pipeline
    """
    
    def __init__(self, topic_arn=None):
        """
        Initialize SNS Notifier
        
        Args:
            topic_arn: ARN of SNS topic. If None, uses environment variable
        """
        self.sns_client = boto3.client('sns')
        self.s3_client = boto3.client('s3')
        self.topic_arn = topic_arn or os.environ.get('SNS_TOPIC_ARN', 
                                                      'arn:aws:sns:us-east-1:123456789012:AgencyMetricsNotifications')
        self.s3_bucket = 'ri.data.artifact.prod'
        self.s3_folder = 'agencySnapshot/failures'
        
        # Message templates
        self.success_subject = "✅ Agency Metrics Pipeline - SUCCESS"
        self.failure_subject = "❌ Agency Metrics Pipeline - FAILURE"
        
        logger.info(f"SNSNotifier initialized with topic: {self.topic_arn}")
    
    def send_notification(self, status='success', **kwargs):
        """
        Send SNS notification based on status
        
        Args:
            status: 'success' or 'failure'
            **kwargs: Additional parameters based on status
                For success: output_folder, uploaded_files_count, execution_time
                For failure: error_message, traceback_str, output_folder
        """
        timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
        
        if status == 'success':
            subject = self.success_subject
            message = self._build_success_message(timestamp, **kwargs)
        else:  # failure
            subject = self.failure_subject
            message = self._build_failure_message(timestamp, **kwargs)
         
    def _build_success_message(self, timestamp, output_folder='', uploaded_files_count=0, execution_time=None, **kwargs):
        """Build success message"""
        message = f"""
Agency Metrics Pipeline completed successfully!

📊 Summary:
- Status: SUCCESS
- Timestamp: {timestamp}
- Output Folder: {output_folder}
- Files Uploaded: {uploaded_files_count}
- S3 Location: s3://{self.s3_bucket}/agencySnapshot/{output_folder}/
{f'- Execution Time: {execution_time}' if execution_time else ''}

All data has been extracted, saved, and uploaded to S3 successfully.
"""
        return message
    
    def _build_failure_message(self, timestamp, error_message='', traceback_str='', output_folder=None, **kwargs):
        """Build failure message with optional zip file"""
        # Create zip and upload if output_folder exists
        zip_link = None
        if output_folder and os.path.exists(output_folder):
            try:
                zip_link = self._zip_and_upload_folder(output_folder)
            except Exception as e:
                logger.error(f"Failed to zip and upload folder: {e}")
        
        message = f"""
Agency Metrics Pipeline FAILED!

❌ Error Details:
- Status: FAILED
- Timestamp: {timestamp}
- Error: {error_message}

📋 Traceback:
{traceback_str}

{f'📦 Debug Files: {zip_link}' if zip_link else '⚠️ No debug files available'}

Please investigate and resolve the issue.
"""
        return message
    
    def _zip_and_upload_folder(self, folder_path):
        """
        Zip a folder and upload to S3, return S3 URL
        
        Args:
            folder_path: Path to folder to zip
            
        Returns:
            S3 URL of uploaded zip file
        """
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        zip_filename = f"failure_{timestamp}.zip"
        zip_path = f"/tmp/{zip_filename}"
        
        # Create zip file
        logger.info(f"Creating zip file: {zip_path}")
        shutil.make_archive(zip_path.replace('.zip', ''), 'zip', folder_path)
        
        # Upload to S3
        s3_key = f"{self.s3_folder}/{zip_filename}"
        logger.info(f"Uploading {zip_path} to s3://{self.s3_bucket}/{s3_key}")
        
        self.s3_client.upload_file(zip_path, self.s3_bucket, s3_key)
        
        # Generate S3 URL
        s3_url = f"s3://{self.s3_bucket}/{s3_key}"
        
        # Clean up local zip
        if os.path.exists(zip_path):
            os.remove(zip_path)
        
        logger.info(f"Zip file uploaded: {s3_url}")
        return s3_url
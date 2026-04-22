"""
    Commission data syncing process for Salesforce Commission_Statement_Details__c Object.
        - Create metadata records for Commission_Statement_Details__c.
        - Compare with the existing records.
        - Delete the changed records.
        - Insert the changed records with new records.
    
    ## author : "Christopher Thokar"
    ## credits : "Sandeep Sigdel"
"""
import os
import sys
import json
import boto3
import shutil
import logging
import hashlib
import argparse
import pandas as pd
from datetime import datetime
from queries_and_configs import *
from configparser import RawConfigParser
from simple_salesforce import Salesforce, SalesforceMalformedRequest


###-------------------- CONFIG SETUP------------------------------------------------------------###

parser = argparse.ArgumentParser(description="Argument configs for org selection")
parser.add_argument('--environment', '-env', choices=['prod','qa'])
parser.add_argument('--resetFolders', '-reset', choices=['y', 'n'], default= 'n')
args = parser.parse_args()

logging.basicConfig(stream=sys.stdout,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%d-%b-%y %H:%M:%S',
                    level=logging.INFO)

logger = logging.getLogger(__name__)
logger.info('Logger Setup Completed')

BATCH_SIZE = 5000
MESSAGE_FOR_SNS = []
root_dir = os.path.dirname(os.path.realpath(__file__))
# WORK_DIR override exists so the Lambda runtime can redirect writes to /tmp,
# since /var/task (root_dir under Lambda) is read-only.
work_dir = os.environ.get('WORK_DIR', root_dir)
config_ini_file_path = os.path.join(root_dir, 'config.ini')
source_folder_path = os.path.join(work_dir, 'src_renamed_cols')
output_folder_path = os.path.join(work_dir, 'output')

if not os.path.exists(source_folder_path):
    os.makedirs(source_folder_path)

if not os.path.exists(output_folder_path):
    os.makedirs(output_folder_path)

csd_csv_path = os.path.join(source_folder_path, 'commission_statement_details__c.csv')
billing_csv_path = os.path.join(source_folder_path, 'billing.csv')
payable_csv_path = os.path.join(source_folder_path, 'payable.csv')
payable_line_csv_path = os.path.join(source_folder_path, 'payable_line.csv')
ap_disbursement_csv_path = os.path.join(source_folder_path, 'ap_disbursement.csv')
commission_rate_csv_path = os.path.join(source_folder_path, 'commission_rate.csv')
outfile_csv_path = os.path.join(output_folder_path, 'Commission_Statement_Details.csv')
error_report_csv_path = os.path.join(output_folder_path, 'insert_error.csv')


###-------------------- GET CSV ----------------------------------------------------------------###

def get_connection(config_file_path, org):
    CONFIG = RawConfigParser()
    CONFIG.read(config_file_path)
    if org == "prod":
        return Salesforce(username = CONFIG[org]['UN'], password = CONFIG[org]['PW'], security_token = CONFIG[org]['TKN'])
    return Salesforce(username = CONFIG[org]['UN'], password = CONFIG[org]['PW'], security_token = CONFIG[org]['TKN'], domain='test')

def get_csv(csv_path, soql_query, table_name):
    if not os.path.exists(csv_path):
        the_query = sf.query_all(query=soql_query)
        temp_df = pd.DataFrame(the_query['records']).drop(columns=['attributes'])
        if table_name:
            cols_to_rename = col_rn_config.get(table_name)
            temp_df = temp_df.rename(columns=cols_to_rename)
        temp_df.to_csv(csv_path, index=False)
    data_frame = pd.read_csv(csv_path, dtype=str)
    return data_frame

def get_normalize_csv(csv_path, soql_query, table_name):
    if not os.path.exists(csv_path):
        the_query = sf.query_all(query=soql_query)
        temp_df = pd.json_normalize(the_query['records'])
        filtered_cols = [col for col in temp_df.columns if 'attributes' not in col]
        temp_df = temp_df[filtered_cols]
        cols_to_rename = col_rn_config.get(table_name)
        temp_df = temp_df.rename(columns=cols_to_rename)
        temp_df.to_csv(csv_path, index=False)
    data_frame = pd.read_csv(csv_path, dtype=str)
    return data_frame

###-------------------- PROCESS MERGES ---------------------------------------------------------###

def config_policyId(row):
    if row['Policy_Id__c_Billing'] == row['Policy_Id__c_Payable']:
        return row['Policy_Id__c_Billing']
    elif not isinstance(row['Policy_Id__c_Billing'], str) and not isinstance(row['Policy_Id__c_Payable'], str):
        return row['Policy_Id__c_Billing']
    elif isinstance(row['Policy_Id__c_Billing'], str) and not isinstance(row['Policy_Id__c_Payable'], str):
        return row['Policy_Id__c_Billing']
    elif not isinstance(row['Policy_Id__c_Billing'], str) and isinstance(row['Policy_Id__c_Payable'], str):
        return row['Policy_Id__c_Payable']
    return f"Policy is different between billing with its related payable records. BillingId: {row['Billing_Id__c']} --- PayableId: {row['Payable_Id__c']}"

def process_merges(billing_df, payable_df, payable_line_df, commission_rate_df, ap_disbursement_df):
    merged_df = pd.merge(billing_df, payable_df, on=['Billing_Id__c'], how='outer', suffixes=['_Billing', '_Payable'])
    merged_df['Policy_Id__c'] = merged_df.apply(config_policyId, axis =1)
    merged_df.drop(columns=['Policy_Id__c_Billing', 'Policy_Id__c_Payable'], inplace=True)
    merged_df = merged_df.merge(payable_line_df, on=['Payable_Id__c'], how='left')
    merged_df = merged_df.merge(commission_rate_df, on=['Policy_Id__c'], how='left')
    merged_df = merged_df.merge(ap_disbursement_df, on=['Payable_Id__c'], how='left')
    merged_df = merged_df.drop_duplicates()
    return merged_df

def create_metadata():
    billing_df = get_csv(billing_csv_path, billing_soql, 'billing')
    payable_df = get_csv(payable_csv_path, payable_soql, 'payable')
    payable_line_df = get_csv(payable_line_csv_path, payable_line_soql, 'payable_line')
    commission_rate_df = get_csv(commission_rate_csv_path, commission_rate_soql, 'commission_rate')
    ap_disbursement_df = get_normalize_csv(ap_disbursement_csv_path, ap_disbursement_soql, 'ap_disbursement')
    merged_df = process_merges(billing_df, payable_df, payable_line_df, commission_rate_df, ap_disbursement_df)
    merged_df.to_csv(outfile_csv_path, index=False)
    logger.info("Metadata extracted and merged successfully...")

def type_conversion(data_frame):
    date_format = "%Y-%m-%d"
    for field in float_fields:
        data_frame[field] = pd.to_numeric(data_frame[field], errors="coerce").astype('float')
    for field in date_fields:
        data_frame[field] = [datetime.strptime(d, date_format).strftime(date_format)
            if not isinstance(d, float) else d for d in data_frame[field]]
    return data_frame

def generate_comparison_key(item):
    concatenated_values = '-'.join(str(item[key]) for key in sorted(item.keys())).encode('utf-8')
    return hashlib.sha256(concatenated_values).hexdigest()

def determine_insert_delete_records(data_frame):
    logger.info("Extracting existing Commission Statement Records...")
    csd_df = get_csv(csd_csv_path, commission_statement_details_soql, False)

    logger.info("Analyzing metadata with existing records for DML operation...")
    
    # Records without Comparison_Key__c will be deleted
    record_having_no_key_df = csd_df[csd_df['Comparison_Key__c'].isna()]
    records_to_delete = [{'Id': record} for record in record_having_no_key_df['Id']]

    # csd_dict contains unchanged record. Additionally may contains record which needs to be updated
    csd_df = csd_df[csd_df['Comparison_Key__c'].notna()]
    csd_list = csd_df.to_dict(orient='records')

    data_frame = type_conversion(data_frame)
    fresh_json = [{k: v for k, v in record.items() if not pd.isna(v)} for record in data_frame.to_dict(orient='records')]
    for record in fresh_json:
        record['Comparison_Key__c'] = generate_comparison_key(record)
    
    fresh_comparison_keys = {d['Comparison_Key__c'] for d in fresh_json}
    records_to_update = [{'Id': d['Id']} for d in csd_list if d['Comparison_Key__c'] not in fresh_comparison_keys]
    total_records_to_delete = records_to_delete + records_to_update

    # Determining the records to be inserted.
    existing_comparison_keys = {d['Comparison_Key__c'] for d in csd_list}
    records_to_insert = [d for d in fresh_json if d['Comparison_Key__c'] not in existing_comparison_keys]

    return records_to_insert, total_records_to_delete

###-------------------- PROCESS DATA INSERTION & DELETION --------------------------------------###

def deleteRecords(records_to_delete):
    if len(records_to_delete) == 0:
        logger.info("No records to update & delete...")
        return True
    logger.info(f"Total Records to delete: {len(records_to_delete)}")
    try:
        logger.info(f"Bulk delete job started...")
        sf.bulk.Commission_Statement_Details__c.delete(records_to_delete)
        logger.info(f"Bulk delete job completed successfully.")
        return True
    except SalesforceMalformedRequest as e:
        logger.info(f"Bulk delete job failed. Error: {e}")
        return False
    except Exception as e:
        logger.info(f"Bulk delete job failed. Error: {e}")
        return False

def insertRecords(list_of_records):
    if len(list_of_records) == 0:
        logger.info("No records to insert...")
    else:
        logger.info(f"Bulk insert job started...")
        logger.info(f"Total Records to insert: {len(list_of_records)}")
        MESSAGE_FOR_SNS.append(f"Total Records to insert: {len(list_of_records)}")
        error_result = []
        success_count = 0
        failed_count = 0
        for i in range(0, len(list_of_records), BATCH_SIZE):
            batch_records = list_of_records[i:i+BATCH_SIZE]
            logger.info(f"Processing Batch {i//BATCH_SIZE + 1} - Records {i+1} to {min(i+BATCH_SIZE, len(list_of_records))}")
            response = sf.bulk.Commission_Statement_Details__c.insert(batch_records)
            if response:
                for record in response:
                    if not record['success']:
                        error_result.append(record['errors'][0])
                        failed_count += 1
                    else:
                        success_count += 1
            else:
                error_result.append({'statusCode': 'ALL_FAILED',
                                    'message': f'Bulk Insert failed', 'fields': []})
            
        result_df = pd.DataFrame(error_result)
        if not result_df.empty:
            result_df.to_csv(error_report_csv_path, index=False)
            result_dict = result_df.to_dict(orient='records')
            result_string = json.dumps(result_dict, indent=4)
            logger.info(f"Insert Error report : {result_string}")
            MESSAGE_FOR_SNS.append(f"Insert Error report : {result_string}")

        logger.info(f"Total Records Inserted : {success_count}")
        MESSAGE_FOR_SNS.append(f"Total Records Inserted : {success_count}")
        logger.info(f"Total Records Failed to Insert: {failed_count}")
        MESSAGE_FOR_SNS.append(f"Total Records Failed to Insert: {failed_count}")


def send_sns_message(message_logs):
    sns_client = boto3.client('sns', region_name = 'us-east-1')
    if message_logs:
        message_logs[0] = "Commission Data Sync Report"
        report_string = "\n\n".join(message_logs)
    else:
        message_logs = [
            "Commission Data Sync Report",
            "Today’s evaluation indicates that the commission data is fully synchronized and up to date. Therefore, there is no need to perform any sync actions at this moment."
            ]
        report_string = "\n\n".join(message_logs)
    try:
        response = sns_client.publish(
            TopicArn = os.getenv('SNS_TOPIC_ARN'),
            Message = report_string
        )
        logger.info(f"SNS Message published successfully : {response}")
    except Exception as e:
        logger.info(f"Error in sending SNS message: {e}")

###-------------------- CREATE METADATA RESULT CSV ------------------------------------------------------###
    
if __name__ == "__main__":
    logger.info("Connecting to Salesforce...")
    sf = get_connection(config_ini_file_path, args.environment)

    logger.info("Extracting metadata...")
    if not os.path.exists(outfile_csv_path):
        create_metadata()
    
    data_frame = pd.read_csv(outfile_csv_path, dtype=str)
    insert_list, delete_list = determine_insert_delete_records(data_frame)
    
    if deleteRecords(delete_list):
        insertRecords(insert_list)
    
    if(args.resetFolders == 'y'):
        print('Deleting extracted files...')
        shutil.rmtree(source_folder_path)
        shutil.rmtree(output_folder_path)
    logger.info("Process completed...")
    send_sns_message(MESSAGE_FOR_SNS)

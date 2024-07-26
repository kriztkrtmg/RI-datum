"""
    Perform Deletion and Insertion in Commission_Statement_Details__c object 
    by consuming metadata created from csv_commission_statement_details.py
"""
import os
import argparse
import pandas as pd
from datetime import datetime
from connection import get_connection
from simple_salesforce import SalesforceMalformedRequest
from queries_and_configs import float_fields, date_fields

###-------------------- CONFIG SETUP------------------------------------------------------------###

parser = argparse.ArgumentParser(description="Argument configs for org selection")
parser.add_argument('--environment', '-env', choices=['prod','qa'])
args = parser.parse_args()

root_dir = os.path.dirname(os.path.realpath(__file__))
config_ini_file_path = os.path.join(root_dir, 'config.ini')
csv_file_path = os.path.join(root_dir, 'output', 'Commission_Statement_Details.csv')
error_report_csv_path = os.path.join(root_dir, 'output', 'insert_error.csv')
BATCH_SIZE = 5000

###---------------------------------------------------------------------------------------------###

def deleteRecords():
    query = "SELECT Id FROM Commission_Statement_Details__c"
    response = sf.query_all(query)
    records_to_delete = [{'Id': record['Id']} for record in response['records']]
    if len(records_to_delete) == 0:
        return True
    print("Total Records to delete: ", len(records_to_delete))
    try:
        sf.bulk.Commission_Statement_Details__c.delete(records_to_delete)
        print(f"Bulk delete job completed successfully.")
        return True
    except SalesforceMalformedRequest as e:
        print(f"Bulk delete error: {e}")
        return False
    except Exception as e:
        print(f"Bulk delete error: {e}")
        return False
    
def type_conversion(data_frame):
        date_format = "%Y-%m-%d"
        for field in float_fields:
            data_frame[field] = pd.to_numeric(data_frame[field], errors="coerce").astype('float')
        for field in date_fields:
            data_frame[field] = [datetime.strptime(d, date_format).strftime(date_format)
                if not isinstance(d, float) else d for d in data_frame[field]]
        return data_frame
    
def insertRecords(list_of_records):
    print(f"Number of Commission_Statement_Details__c records to insert : {len(list_of_records)}")
    error_result = []
    success_count = 0
    failed_count = 0
    for i in range(0, len(list_of_records), BATCH_SIZE):
        batch_records = list_of_records[i:i+BATCH_SIZE]
        print(f"Processing Batch {i//BATCH_SIZE + 1} - Records {i+1} to {min(i+BATCH_SIZE, len(list_of_records))}")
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

    print(f"Total Records Inserted : {success_count}")
    print(f"Total Records Failed to Insert: {failed_count}")

if __name__ == "__main__":
    sf = get_connection(config_ini_file_path, args.environment)
    print("Deleting All Records From Commission_Statement_Details__c In Progress...")
    if deleteRecords():
        data_frame = pd.read_csv(csv_file_path, dtype=str)
        data_frame = type_conversion(data_frame)
        list_of_json = [{k: v for k, v in record.items() if not pd.isna(v)} for record in data_frame.to_dict(orient='records')]
        insertRecords(list_of_json)
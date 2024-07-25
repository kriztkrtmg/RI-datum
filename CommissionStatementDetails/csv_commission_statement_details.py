# Generate metadata for Commission Statement Details
import os
import argparse
import pandas as pd
from simple_salesforce import Salesforce
from queries_and_configs import *
from connection import get_connection

###-------------------- CONFIG SETUP------------------------------------------------------------###

parser = argparse.ArgumentParser(description="Argument configs for org selection")
parser.add_argument('--environment', '-env', choices=['prod','qa'])
args = parser.parse_args()

root_dir = os.path.dirname(os.path.realpath(__file__))
config_ini_file_path = os.path.join(root_dir, 'config.ini')
source_folder_path = os.path.join(root_dir, 'src_renamed_cols')
output_folder_path = os.path.join(root_dir, 'output')

if not os.path.exists(source_folder_path):
    os.makedirs(source_folder_path)

if not os.path.exists(output_folder_path):
    os.makedirs(output_folder_path)

billing_csv_path = os.path.join(source_folder_path, 'billing.csv')
payable_csv_path = os.path.join(source_folder_path, 'payable.csv')
payable_line_csv_path = os.path.join(source_folder_path, 'payable_line.csv')
ap_disbursement_csv_path = os.path.join(source_folder_path, 'ap_disbursement.csv')
commission_rate_csv_path = os.path.join(source_folder_path, 'commission_rate.csv')
outfile_csv_path = os.path.join(output_folder_path, 'Commission_Statement_Details.csv')


###-------------------- GET CSV ----------------------------------------------------------------###

def get_csv(csv_path, soql_query, table_name):
    if not os.path.exists(csv_path):
        the_query = sf.query_all(query=soql_query)
        temp_df = pd.DataFrame(the_query['records']).drop(columns=['attributes'])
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
    return "Not Same"

def process_merges(billing_df, payable_df, payable_line_df, commission_rate_df, ap_disbursement_df):
    merged_df = pd.merge(billing_df, payable_df, on=['Billing_Id__c'], how='outer', suffixes=['_Billing', '_Payable'])
    merged_df['Policy_Id__c'] = merged_df.apply(config_policyId, axis =1)

    merged_df.drop(columns=['Policy_Id__c_Billing', 'Policy_Id__c_Payable'], inplace=True)
    merged_df = merged_df.merge(payable_line_df, on=['Payable_Id__c'], how='left')
    merged_df = merged_df.merge(commission_rate_df, on=['Policy_Id__c'], how='left')
    merged_df = merged_df.merge(ap_disbursement_df, on=['Payable_Id__c'], how='left')

    merged_df = merged_df.drop_duplicates()

    return merged_df


###-------------------- CREATE METADATA RESULT CSV ------------------------------------------------------###
    

if __name__ == "__main__":
    sf = get_connection(config_ini_file_path, args.environment)
    billing_df = get_csv(billing_csv_path, billing_soql, 'billing')
    payable_df = get_csv(payable_csv_path, payable_soql, 'payable')
    payable_line_df = get_csv(payable_line_csv_path, payable_line_soql, 'payable_line')
    commission_rate_df = get_csv(commission_rate_csv_path, commission_rate_soql, 'commission_rate')
    ap_disbursement_df = get_normalize_csv(ap_disbursement_csv_path, ap_disbursement_soql, 'ap_disbursement')
    merged_df = process_merges(billing_df, payable_df, payable_line_df, commission_rate_df, ap_disbursement_df)
    merged_df.to_csv(outfile_csv_path, index=False)



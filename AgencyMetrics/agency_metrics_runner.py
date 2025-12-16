import argparse
from util.logger_config import logger
from Connector.connector import Connector
from Extractor.data_extractor import DataExtractor
from Loader.data_loader import DataLoader


parser = argparse.ArgumentParser(description="Salesforce Agency Metrics Snapshot Project")
parser.add_argument('--environment', '-env', choices=['prod','qa'])
args = parser.parse_args()

logger.info(f"Environment: {args.environment}")

# def get_dummy_data_frame():
#     import pandas as pd
#     df = pd.DataFrame({
#         'policy_id': [1, 2, 3],
#         'policy_number': ['Policy 1', 'Policy 2', 'Policy 3'],
#         'account_id': [1, 2, 1],
#         'account_name': ['Account Name 1', 'Account Name 2', 'Account Name 1'],
#         'account_type': ['Individual_Account_Customer', 'Business_Account_Customer', 'Individual_Account_Customer'],
#         'customer_id': [1, 2, 1],
#         'status': ['Active', 'Inactive', 'Active'],
#         'department': ['Personal', 'Commercial', 'Personal'],
#         'line_of_business': ['Homeowners', 'Business Owners', 'Personal Auto'],
#         'carrier_id': ['IC_HOMEOWNERS', 'IC_BUSINESS_OWNERS', 'IC_PERSONAL_AUTO'],
#         'carrier_name': ['Homeowners', 'Business Owners', 'Personal Auto'],
#         'state_code': ['CA', 'NY', 'CA'],
#         'valid_from': ['2021-01-01T00:00:00Z', '2021-01-02T00:00:00Z', '2021-01-03T00:00:00Z'],
#     })
#     return df

if __name__ == "__main__":
    connector = Connector(args.environment)
    print("HAHA")
    # extractor = DataExtractor(connector.get_salesforce_connector())
    # data_frame = extractor.extract_data()
    # loader = DataLoader(connector.get_supabase_connector())
    # loader.load_data('policies_history', data_frame)

    # extractor = DataExtractor(connector.get_salesforce_connector())
    # data_frame = extractor.extract_data()
    # loader = DataLoader(connector.get_supabase_connector())
    # get_dummy_data_frame = get_dummy_data_frame()
    # loader.load_data('policies_history', get_dummy_data_frame)
    # print(get_dummy_data_frame)
    # loader.load_data('policies_history', data_frame)

    # Navigate to Folder
    # # Create venv
    # python3 -m venv venv
    # # Activate
    # source venv/bin/activate
    # # Install
    # pip install --upgrade pip
    # pip install -r requirements.txt
    # Run the script
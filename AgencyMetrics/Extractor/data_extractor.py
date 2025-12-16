import pandas as pd
from Extractor.queries_and_configs import *
from util.logger_config import logger
from collections import OrderedDict

class DataExtractor(object):

    def __init__(self, sf_conn):
        self.sf_conn = sf_conn

    def get_policy_details(self):
        try:
            query_result = self.sf_conn.query_all(policy_details_soql)
            records = []
            for record in query_result['records']:
                # Remove attributes
                record_dict = {k: v for k, v in record.items() if k != 'attributes'}

                # Recursively convert OrderedDict to dict
                def to_dict(obj):
                    if isinstance(obj, OrderedDict):
                        return dict(obj)
                    elif isinstance(obj, dict):
                        return {k: to_dict(v) for k, v in obj.items()}
                    elif isinstance(obj, list):
                        return [to_dict(item) for item in obj]
                    return obj
                
                record_dict = {k: to_dict(v) for k, v in record_dict.items()}
                records.append(record_dict)

            # Use json_normalize to flatten nested structures
            query_df = pd.json_normalize(records, sep='_')
            return query_df
        except Exception as e:
            logger.error(f"Error getting policy details: {e}")
            raise e

    def extract_data(self):
        policy_details_df = self.get_policy_details()
        policy_details_df = policy_details_df[required_columns]
        policy_details_df = policy_details_df.rename(columns=field_mapper)
        policy_details_df.to_excel('policy_v3.xlsx', index=False)
        return policy_details_df
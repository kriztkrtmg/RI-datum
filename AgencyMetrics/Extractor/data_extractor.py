import pandas as pd
from datetime import datetime

from Extractor.queries_and_configs import *
from Extractor.agency_and_branch import AgencyAndBranch
from util.logger_config import logger
from collections import OrderedDict
from Extractor.sf_queries import *

class DataExtractor(object):

    def __init__(self, sf_conn):
        self.sf_conn = sf_conn
        self.agency_and_branch = AgencyAndBranch(sf_conn)

        self.query_registry = {
            "BRANCH_SUMMARY_QUERIES": {
                'branch_summary': BRANCH_SUMMARY,
                'branch_summary_this_month': BRANCH_SUMMARY_THIS_MONTH,
                'new_policies': BRANCH_NEW_POLICIES,
                'lost_policies': BRANCH_LOST_POLICIES_THIS_MONTH,
                'renewed_policies': BRANCH_RENEWED_POLICIES,
                'rewritten_policies': BRANCH_REWRITTEN_POLICIES,
                'customers_with_email': BRANCH_CUSTOMERS_WITH_EMAIL,
                'department_breakdown': DEPARTMENT_BREAKDOWN,
                'new_customers': NEW_CUSTOMERS,
                'active_customers_last_month': ACTIVE_CUSTOMERS_LAST_MONTH,
                'retained_customers_yesterday': RETAINED_CUSTOMERS_YESTERDAY,
                'lost_customers': LOST_CUSTOMERS,
                'customer_longevity': CUSTOMER_LONGEVITY,
                'lost_customers_this_month': LOST_CUSTOMERS_THIS_MONTH,
                'new_customers_this_month': NEW_CUSTOMERS_THIS_MONTH,
                'new_policies_this_month': BRANCH_NEW_POLICIES_THIS_MONTH,
                'rewritten_policies_this_month': BRANCH_REWRITTEN_POLICIES_THIS_MONTH,
                'renewed_policies_this_month': BRANCH_RENEWED_POLICIES_THIS_MONTH,
                'expiring_policies_this_month': BRANCH_EXPIRING_POLICIES_THIS_MONTH,
                'cancelled_policies_this_month': BRANCH_CANCELLED_POLICIES_THIS_MONTH
            },
            "DISTRIBUTION_QUERIES": {
                'state_distribution': STATE_DISTRIBUTION,
                'carrier_distribution': CARRIER_DISTRIBUTION,
                'lob_distribution': LOB_DISTRIBUTION
            }
        }

        if datetime.now().day == 15:
            self.query_registry['BRANCH_SUMMARY_QUERIES']['lost_policies_last_month'] = BRANCH_LOST_POLICIES_LAST_MONTH
            self.query_registry['BRANCH_SUMMARY_QUERIES']['active_policies_last_month_end'] = ACTIVE_POLICIES_LAST_MONTH_END

    def get_sf_query_result(self, key, query):
        print(f"Getting {key} details...")
        try:
            query_result = self.sf_conn.query_all(query)
            query_df = pd.json_normalize(query_result['records'])
            query_df = query_df[[col for col in query_df.columns if 'attributes' not in col.lower()]]
            return query_df
        except Exception as e:
            logger.error(f"Error getting policy details: {e}")
            raise e

    def get_metric_data(self, query_metric, query_group):
        all_queried_data = {}
        for key, value in query_group.items():
            data_frame = self.get_sf_query_result(key, value)
            all_queried_data[key] = data_frame
        return all_queried_data

    def extract_data(self):
        '''
        returns dataframe for each query in query_registry
        extracted_data = {
            "Query Registry Key Name": {
                "Query Key Name": DataFrame of SOQL Query String,
                "Query Key Name": DataFrame of SOQL Query String,
            }
        '''
        extracted_data = {}
        for query_metric, query_group in self.query_registry.items():
            extracted_data[query_metric] = self.get_metric_data(query_metric, query_group)
        return extracted_data

    def get_branch_agency_mapper(self):
        print("Getting branch agency mapper...")
        return self.agency_and_branch.get_branch_agency_mapper()
import pandas as pd
import time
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
                'lost_customers': LOST_CUSTOMERS,
                'customer_longevity': CUSTOMER_LONGEVITY,
                'lost_customers_this_month': LOST_CUSTOMERS_THIS_MONTH,
                'new_customers_this_month': NEW_CUSTOMERS_THIS_MONTH,
                'new_policies_this_month': BRANCH_NEW_POLICIES_THIS_MONTH,
                'rewritten_policies_this_month': BRANCH_REWRITTEN_POLICIES_THIS_MONTH,
                'renewed_policies_this_month': BRANCH_RENEWED_POLICIES_THIS_MONTH,
                'expiring_policies_this_month': BRANCH_EXPIRING_POLICIES_THIS_MONTH,
                'cancelled_policies_this_month': BRANCH_CANCELLED_POLICIES_THIS_MONTH,
                'last_month_lost_policies': BRANCH_LOST_POLICIES_LAST_MONTH,
                'active_policies_last_month': ACTIVE_POLICIES_LAST_MONTH_END
            },
            "DISTRIBUTION_QUERIES": {
                'state_distribution': STATE_DISTRIBUTION,
                # 'carrier_distribution': CARRIER_DISTRIBUTION,
                'lob_distribution': LOB_DISTRIBUTION
            }
        }
        
        if datetime.now().day >= 16:
            self.query_registry["BRANCH_SUMMARY_QUERIES"]['retained_customers_yesterday'] = RETAINED_CUSTOMERS_YESTERDAY

    def get_sf_query_result(self, key: str, query: str) -> pd.DataFrame:
        t0 = time.time()
        logger.info(f"    [QUERY START] {key}")
        try:
            query_result = self.sf_conn.query_all(query)
            query_df = pd.json_normalize(query_result['records'])
            query_df = query_df[[col for col in query_df.columns if 'attributes' not in col.lower()]]
            elapsed = time.time() - t0
            logger.info(f"    [QUERY DONE ] {key:<45} → {len(query_df):>5} rows  ({elapsed:.2f}s)")
            return query_df
        except Exception as e:
            elapsed = time.time() - t0
            logger.error(f"    [QUERY FAIL ] {key} — {type(e).__name__}: {e}  ({elapsed:.2f}s)")
            raise e

    def get_metric_data(self, query_metric: str, query_group: dict) -> dict:
        all_queried_data = {}
        total = len(query_group)
        logger.info(f"  Running {total} queries for group '{query_metric}'...")
        for idx, (key, value) in enumerate(query_group.items(), start=1):
            logger.info(f"  [{idx}/{total}] Querying: {key}")
            data_frame = self.get_sf_query_result(key, value)
            all_queried_data[key] = data_frame
        logger.info(f"  Group '{query_metric}' — all {total} queries complete.")
        return all_queried_data

    def extract_data(self) -> dict:
        '''
        returns dataframe for each query in query_registry
        extracted_data = {
            "Query Registry Key Name": {
                "Query Key Name": DataFrame of SOQL Query String,
                "Query Key Name": DataFrame of SOQL Query String,
            }
        '''
        extracted_data = {}
        group_count = len(self.query_registry)
        for g_idx, (query_metric, query_group) in enumerate(self.query_registry.items(), start=1):
            logger.info(f"--- Query group [{g_idx}/{group_count}]: {query_metric} ---")
            extracted_data[query_metric] = self.get_metric_data(query_metric, query_group)
        return extracted_data

    def get_branch_agency_mapper(self) -> dict:
        logger.info("  Fetching branch-agency mapper from Salesforce...")
        t0 = time.time()
        result = self.agency_and_branch.get_branch_agency_mapper()
        logger.info(f"  Branch-agency mapper ready: {len(result)} entries  ({time.time() - t0:.2f}s)")
        return result
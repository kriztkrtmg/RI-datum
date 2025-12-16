import pandas as pd
from Extractor.queries import *
from util.logger_config import logger

class DataExtractor(object):

    def __init__(self, sf_conn):
        self.sf_conn = sf_conn

    def get_total_policies(self):
        try:
            query_result = self.sf_conn.query_all(total_policies_soql)
            query_df = pd.DataFrame(query_result['records']).drop(columns=['attributes'])
            return query_df
        except Exception as e:
            logger.error(f"Error getting total policies: {e}")
            raise e

    def extract_data(self):
        total_policies_df = self.get_total_policies()
        logger.info(f"Total policies dataframe: {total_policies_df}")
        return total_policies_df
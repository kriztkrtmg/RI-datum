import pandas as pd
from util.logger_config import logger

class DataLoader(object):

    def __init__(self, supabase_conn):
        self.supabase_conn = supabase_conn
        self.batch_size = 1000

    def insert_data_in_batches(self, table_name, data_frame):
        try:
            data_dict = [{k: v for k, v in record.items() if not pd.isna(v)} for record in data_frame.to_dict(orient='records')]
            logger.info(f"Bulk insert job started...")
            logger.info(f"Total Records to insert: {len(data_dict)}")
            for i in range(0, len(data_dict), self.batch_size):
                batch_data = data_dict[i:i+self.batch_size]
                logger.info(f"Processing Batch {i//self.batch_size + 1} - Records {i+1} to {min(i+self.batch_size, len(data_dict))}")
                response = self.supabase_conn.table(table_name).insert(batch_data).execute()
                if response:
                    logger.info(f"✓ Successfully inserted {len(response.data)} records")
                else:
                    logger.error(f"Error inserting batch: {response}")
        except Exception as e:
            logger.error(f"Error inserting data in batches: {e}")
            raise e

    def load_data(self, table_name, data_frame):
        try:
            logger.info(f"Loading data for table: {table_name}...")
            self.insert_data_in_batches(table_name, data_frame)
            logger.info(f"✓ Data loaded successfully for table: {table_name}")
        except Exception as e:
            logger.error(f"Error loading data for table: {table_name}: {e}")
            raise e
import pandas as pd
from util.logger_config import logger

class DataLoader(object):

    def __init__(self, org_connector):
        self.org_connector = org_connector
        self.batch_size = 1000

        self.data_loader_registry = {
            "salesforce": self.load_data_to_salesforce_org,
            "supabase": self.load_data_to_supabase_org,
        }

    def insert_data_in_salesforce_batches(self, object_name, data_frame):
        try:
            # error_result = []
            # success_count = 0
            # failed_count = 0
            data_dict = [{k: v for k, v in record.items() if not pd.isna(v)} for record in data_frame.to_dict(orient='records')]
            logger.info(f"Bulk insert job started for {object_name}...")
            logger.info(f"Total Records to insert: {len(data_dict)}")
            for i in range(0, len(data_dict), self.batch_size):
                batch_data = data_dict[i:i+self.batch_size]
                logger.info(f"Processing Batch {i//self.batch_size + 1} - Records {i+1} to {min(i+self.batch_size, len(data_dict))}")
                
                bulk_object = getattr(self.org_connector.bulk, object_name)
                response = bulk_object.insert(batch_data)
                # if response:
                #     for record in response:
                #         if not record['success']:
                #             error_result.append(record['errors'][0])
                #             failed_count += 1
                #         else:
                #             success_count += 1
                # else:
                #     error_result.append({'statusCode': 'ALL_FAILED',
                #                         'message': f'Bulk Insert failed', 'fields': []})
            # result_df = pd.DataFrame(error_result)
            # if not result_df.empty:
            #     result_df.to_csv('error_report_salesforce.csv', index=False)

        except Exception as e:
            logger.error(f"Error inserting data in batches: {e}")
            raise e

    def insert_data_in_supabase_batches(self, table_name, data_frame):
        try:
            data_dict = [{k: v for k, v in record.items() if not pd.isna(v)} for record in data_frame.to_dict(orient='records')]
            logger.info(f"Bulk insert job started for {table_name}...")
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

    def load_data_to_salesforce_org(self, transformed_data):
        for object_name, data_frame in transformed_data.items():
            self.insert_data_in_salesforce_batches(object_name, data_frame)

    def load_data_to_supabase_org(self, transformed_data):
        for table_name, data_frame in transformed_data.items():
            self.insert_data_in_supabase_batches(table_name, data_frame)

    def load_data(self, transformed_data, dest_org):
        try:
            load_data_function = self.data_loader_registry.get(dest_org)
            load_data_function(transformed_data)
        except Exception as e:
            logger.error(f"Error loading data: {e}")
            raise e
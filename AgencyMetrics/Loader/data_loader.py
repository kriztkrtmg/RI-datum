import pandas as pd
import time
from util.logger_config import logger


class DataLoader(object):

    def __init__(self, org_connector):
        self.org_connector = org_connector
        self.batch_size = 1000

        self.data_loader_registry = {
            "salesforce": self.load_data_to_salesforce_org,
            "supabase": self.load_data_to_supabase_org,
        }

    def insert_data_in_salesforce_batches(self, object_name: str, data_frame: pd.DataFrame) -> None:
        try:
            data_dict = [
                {k: v for k, v in record.items() if not pd.isna(v)}
                for record in data_frame.to_dict(orient='records')
            ]
            total_records = len(data_dict)
            total_batches = (total_records + self.batch_size - 1) // self.batch_size
            success_count = 0
            failed_count = 0
            error_result = []

            logger.info(f"  [LOAD] Bulk insert → {object_name}  |  {total_records} records  |  {total_batches} batch(es) of {self.batch_size}")
            job_start = time.time()

            for i in range(0, total_records, self.batch_size):
                batch_num = i // self.batch_size + 1
                batch_data = data_dict[i:i + self.batch_size]
                batch_start = time.time()
                logger.info(f"  [LOAD]   Batch {batch_num}/{total_batches} — records {i + 1}–{min(i + self.batch_size, total_records)} ...")

                bulk_object = getattr(self.org_connector.bulk, object_name)
                response = bulk_object.insert(batch_data)

                if response:
                    batch_success = sum(1 for r in response if r.get('success'))
                    batch_failed  = sum(1 for r in response if not r.get('success'))
                    success_count += batch_success
                    failed_count  += batch_failed
                    for r in response:
                        if not r.get('success'):
                            error_result.append(r.get('errors', [{'message': 'unknown error'}])[0])
                    elapsed = time.time() - batch_start
                    status = "✓" if batch_failed == 0 else "⚠"
                    logger.info(f"  [LOAD]   {status} Batch {batch_num}/{total_batches} done — success: {batch_success}, failed: {batch_failed}  ({elapsed:.2f}s)")
                else:
                    failed_count += len(batch_data)
                    error_result.append({'statusCode': 'ALL_FAILED', 'message': 'Bulk insert returned no response', 'fields': []})
                    logger.error(f"  [LOAD]   ✗ Batch {batch_num}/{total_batches} — no response from Salesforce bulk API")

            total_elapsed = time.time() - job_start
            logger.info(
                f"  [LOAD] {object_name} complete — "
                f"✓ {success_count} inserted, ✗ {failed_count} failed  "
                f"(total: {total_records}, elapsed: {total_elapsed:.2f}s)"
            )
            if error_result:
                logger.warning(f"  [LOAD] {len(error_result)} error(s) recorded for {object_name}:")
                for err in error_result[:10]:  # cap at 10 to avoid log flooding
                    logger.warning(f"    • {err}")
                if len(error_result) > 10:
                    logger.warning(f"    ... and {len(error_result) - 10} more errors (first 10 shown)")

        except Exception as e:
            logger.error(f"  [LOAD] ✗ Exception during bulk insert for '{object_name}': {type(e).__name__}: {e}")
            raise e

    def insert_data_in_supabase_batches(self, table_name: str, data_frame: pd.DataFrame) -> None:
        try:
            data_dict = [
                {k: v for k, v in record.items() if not pd.isna(v)}
                for record in data_frame.to_dict(orient='records')
            ]
            total_records = len(data_dict)
            total_batches = (total_records + self.batch_size - 1) // self.batch_size
            success_count = 0

            logger.info(f"  [LOAD] Supabase insert → {table_name}  |  {total_records} records  |  {total_batches} batch(es)")
            job_start = time.time()

            for i in range(0, total_records, self.batch_size):
                batch_num = i // self.batch_size + 1
                batch_data = data_dict[i:i + self.batch_size]
                batch_start = time.time()
                logger.info(f"  [LOAD]   Batch {batch_num}/{total_batches} — records {i + 1}–{min(i + self.batch_size, total_records)} ...")

                response = self.org_connector.table(table_name).insert(batch_data).execute()
                elapsed = time.time() - batch_start

                if response and response.data:
                    inserted = len(response.data)
                    success_count += inserted
                    logger.info(f"  [LOAD]   ✓ Batch {batch_num}/{total_batches} — {inserted} records inserted  ({elapsed:.2f}s)")
                else:
                    logger.error(f"  [LOAD]   ✗ Batch {batch_num}/{total_batches} — unexpected response: {response}  ({elapsed:.2f}s)")

            total_elapsed = time.time() - job_start
            logger.info(f"  [LOAD] {table_name} complete — ✓ {success_count}/{total_records} inserted  ({total_elapsed:.2f}s)")

        except Exception as e:
            logger.error(f"  [LOAD] ✗ Exception during Supabase insert for '{table_name}': {type(e).__name__}: {e}")
            raise e

    def load_data_to_salesforce_org(self, transformed_data: dict) -> None:
        objects = list(transformed_data.keys())
        logger.info(f"  Loading {len(objects)} Salesforce object(s): {objects}")
        for obj_idx, (object_name, data_frame) in enumerate(transformed_data.items(), start=1):
            logger.info(f"  [{obj_idx}/{len(objects)}] Starting load for: {object_name}  ({len(data_frame)} rows)")
            self.insert_data_in_salesforce_batches(object_name, data_frame)

    def load_data_to_supabase_org(self, transformed_data: dict) -> None:
        tables = list(transformed_data.keys())
        logger.info(f"  Loading {len(tables)} Supabase table(s): {tables}")
        for tbl_idx, (table_name, data_frame) in enumerate(transformed_data.items(), start=1):
            logger.info(f"  [{tbl_idx}/{len(tables)}] Starting load for: {table_name}  ({len(data_frame)} rows)")
            self.insert_data_in_supabase_batches(table_name, data_frame)

    def load_data(self, transformed_data: dict, dest_org: str) -> None:
        try:
            load_data_function = self.data_loader_registry.get(dest_org)
            if not load_data_function:
                raise ValueError(f"No loader registered for dest_org='{dest_org}'. Valid options: {list(self.data_loader_registry.keys())}")
            load_data_function(transformed_data)
        except Exception as e:
            logger.error(f"  [LOAD] ✗ load_data() failed for dest_org='{dest_org}': {type(e).__name__}: {e}")
            raise e

import pandas as pd
import os
import json
import logging
import time
from abc import ABC, abstractmethod
from datetime import datetime, date
from typing import Dict, Any, List, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from Connector.salesforce_connection import SalesforceService

logger = logging.getLogger(__name__)


class BaseSalesforceBulkLoader:
    """Base class for Salesforce bulk loaders"""

    BATCH_SIZE = 200
    OBJECT_NAME = None
    ID_FIELD = None
    COLUMN_MAPPING = {}
    MAX_WORKERS = 5  # Number of parallel threads for bulk uploads

    def __init__(self, environment: str = 'qa', output_dir: str = None):
        self._validate_config()
        self.environment = environment
        self.output_dir = output_dir or os.path.join(os.getcwd(), 'Output')
        os.makedirs(self.output_dir, exist_ok=True)
        self.sf_client = SalesforceService().client

    def _validate_config(self):
        """Validate required class attributes are set"""
        for attr in ('OBJECT_NAME', 'ID_FIELD', 'COLUMN_MAPPING'):
            if not getattr(self, attr):
                raise ValueError(f"{self.__class__.__name__} must set {attr}")

    def _map_to_salesforce_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """Map transformer columns to Salesforce API field names"""
        if df.empty:
            return df

        df = df.copy()
        df = df.rename(columns={
            k: v for k, v in self.COLUMN_MAPPING.items() if k in df.columns
        })

        if 'Snapshot_Date__c' in df.columns:
            df['Snapshot_Date__c'] = (
                pd.to_datetime(df['Snapshot_Date__c'], errors='coerce')
                .dt.strftime('%Y-%m-%d')
                .replace('NaT', None)
            )

        valid = set(self.COLUMN_MAPPING.values())
        return df[[c for c in df.columns if c in valid]]

    @staticmethod
    def _clean_records(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove null/NaN/empty values for Salesforce API compatibility"""
        return [
            {k: v for k, v in r.items() if v not in (None, '') and pd.notna(v)}
            for r in records
        ]

    @staticmethod
    def _batches(data, size):
        """Yield successive chunks of data"""
        for i in range(0, len(data), size):
            yield data[i:i + size]

    @staticmethod
    def _serialize_dates(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert datetime/date objects to ISO format strings for Salesforce API"""
        serialized = []
        for record in data:
            serialized_record = {}
            for key, value in record.items():
                if isinstance(value, (datetime, date)):
                    serialized_record[key] = value.isoformat()
                elif pd.isna(value):
                    serialized_record[key] = None
                else:
                    serialized_record[key] = value
            serialized.append(serialized_record)
        return serialized

    def _bulk_insert(self, records: List[Dict[str, Any]], max_retries: int = 2, retry_delay: float = 2.0) -> Tuple[List[str], List[str]]:
        """
        Perform parallel bulk insert into Salesforce.
        Preserves record order and returns (created_ids, errors).
        """
        bulk_api = getattr(self.sf_client.bulk, self.OBJECT_NAME)

        batches = list(self._batches(records, self.BATCH_SIZE))
        batch_results = [None] * len(batches)

        def upload_batch(batch: List[Dict[str, Any]], index: int):
            for attempt in range(max_retries + 1):
                try:
                    logger.info(
                        f"Batch {index + 1}/{len(batches)} "
                        f"(records={len(batch)}, attempt={attempt + 1})"
                    )

                    results = bulk_api.insert(self._serialize_dates(batch))

                    ids = [
                        r.get("id") if r.get("success") else None
                        for r in results
                    ]
                    errors = [
                        None if r.get("success")
                        else r.get("errors", [{}])[0].get("message", "Unknown error")
                        for r in results
                    ]

                    return index, ids, errors

                except Exception as e:
                    logger.warning(
                        f"Batch {index + 1} attempt {attempt + 1} failed: {e}"
                    )
                    if attempt < max_retries:
                        time.sleep(retry_delay)
                    else:
                        return (
                            index,
                            [None] * len(batch),
                            [str(e)] * len(batch),
                        )

        # Parallel execution
        with ThreadPoolExecutor(max_workers=self.MAX_WORKERS) as executor:
            futures = {
                executor.submit(upload_batch, batch, i): i
                for i, batch in enumerate(batches)
            }

            for future in as_completed(futures):
                index, ids, errors = future.result()
                batch_results[index] = (ids, errors)

        # Flatten results (preserves original order)
        created_ids, error_msgs = [], []
        for ids, errors in batch_results:
            created_ids.extend(ids)
            error_msgs.extend(errors)

        return created_ids, error_msgs

    def _path(self, suffix: str, ts: str, ext: str) -> str:
        """Generate output file path"""
        return os.path.join(
            self.output_dir,
            f'{self.OBJECT_NAME.lower()}_{suffix}-{self.environment}-{ts}.{ext}'
        )

    def _save_csv(self, df: pd.DataFrame, path: str) -> str:
        """Save DataFrame to CSV, return path or None on failure"""
        try:
            df.to_csv(path, index=False)
            return path
        except Exception as e:
            logger.warning(f"Failed to save CSV: {e}")
            return None

    def _save_json(self, data: List[Dict], path: str) -> str:
        """Save data to JSON, return path or None on failure"""
        try:
            with open(path, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            return path
        except Exception as e:
            logger.warning(f"Failed to save JSON: {e}")
            return None

    def load(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Load data to Salesforce object"""
        if df.empty:
            return self._empty_result(df)

        sf_df = self._map_to_salesforce_fields(df)
        if sf_df.empty:
            return self._empty_result(df, failed=len(df))

        ts = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Save mapped data
        mapped_csv = self._save_csv(sf_df, self._path('mapped', ts, 'csv'))

        # Clean and save records
        records = self._clean_records(sf_df.to_dict('records'))
        json_file = self._save_json(records, self._path('to_insert', ts, 'json'))

        # Bulk insert
        ids, errors = self._bulk_insert(records)

        # Build result DataFrame with padding if needed
        result_df = df.assign(**{
            self.ID_FIELD: ids[:len(df)] + [None] * max(0, len(df) - len(ids)),
            'Insert_Error__c': errors[:len(df)] + ['No result'] * max(0, len(df) - len(errors))
        })

        # Save results
        result_csv = self._save_csv(result_df, self._path('result', ts, 'csv'))

        success = sum(1 for i in ids if i is not None)
        return {
            'successful_count': success,
            'failed_count': len(ids) - success,
            'result_df': result_df,
            'mapped_csv_file': mapped_csv,
            'json_output_file': json_file,
            'result_csv_file': result_csv
        }

    @staticmethod
    def _empty_result(df: pd.DataFrame, failed: int = 0) -> Dict[str, Any]:
        """Return empty result structure"""
        return {
            'successful_count': 0,
            'failed_count': failed,
            'result_df': df,
            'mapped_csv_file': None,
            'json_output_file': None,
            'result_csv_file': None
        }


"""Base extractor for Salesforce data extraction"""

import pandas as pd
from typing import Dict, Optional
from Connector.salesforce_connection import SalesforceService


class BaseExtractor:
    """Base class for extracting data from Salesforce"""
    
    def __init__(self, queries: Optional[Dict[str, str]] = None):
        self.sf = SalesforceService()
        self._queries = queries
    
    def _to_dataframe(self, records: list) -> pd.DataFrame:
        """Convert Salesforce records to DataFrame, removing metadata attributes"""
        if not records:
            return pd.DataFrame()
        cleaned_records = [
            {k: v for k, v in record.items() if k != 'attributes'} 
            for record in records
        ]
        return pd.DataFrame(cleaned_records)
    
    def get_queries(self) -> Dict[str, str]:
        """Return dictionary of query names to SOQL queries"""
        if self._queries is not None:
            return self._queries
        return self._get_queries_impl()
    
    def _get_queries_impl(self) -> Dict[str, str]:
        """Override in subclasses to return queries if not provided in __init__"""
        if self._queries is None:
            raise NotImplementedError(
                "Either provide queries in __init__ or override _get_queries_impl()"
            )
        return self._queries
    
    def extract_query(self, query_name: str) -> pd.DataFrame:
        """Extract data for a specific query by name"""
        queries = self.get_queries()
        if query_name not in queries:
            raise ValueError(
                f"Unknown query: {query_name}. "
                f"Available queries: {list(queries.keys())}"
            )
        
        query = queries[query_name]
        records = self.sf.query(query)
        return self._to_dataframe(records)
    
    def extract_all(self) -> Dict[str, pd.DataFrame]:
        """Extract all queries and return as dictionary of DataFrames"""
        results = {}
        queries = self.get_queries()
        
        for query_name in queries.keys():
            try:
                df = self.extract_query(query_name)
                results[query_name] = df
            except Exception as e:
                results[query_name] = pd.DataFrame()
        
        return results


"""Salesforce connection service"""

from typing import List, Dict, Any
from simple_salesforce import Salesforce
from Config.config import (
    SF_USERNAME,
    SF_PASSWORD,
    SF_SECURITY_TOKEN,
    SF_DOMAIN,
)


class SalesforceService:
    """Service for connecting to Salesforce and executing SOQL queries"""
    
    def __init__(self):
        self.client: Salesforce = self._connect()
    
    def _connect(self) -> Salesforce:
        """Connect to Salesforce"""
        try:
            return Salesforce(
                username=SF_USERNAME,
                password=SF_PASSWORD,
                security_token=SF_SECURITY_TOKEN,
                domain=SF_DOMAIN,
            )
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Salesforce: {e}") from e
    
    def query(self, soql: str) -> List[Dict[str, Any]]:
        """Execute SOQL query and return all records"""
        result = self.client.query_all(soql)
        records = result.get("records", [])
        
        # Remove Salesforce metadata from records
        for record in records:
            record.pop("attributes", None)
        
        return records

"""Salesforce data extractors"""

from typing import Dict
from ETL.Base.base_extractor import BaseExtractor
from ETL.Queries.query_registry import BRANCH_SUMMARY_QUERIES, DISTRIBUTION_QUERIES


class BranchSummaryExtractor(BaseExtractor):
    """Extracts branch summary metrics from Salesforce"""
    
    def _get_queries_impl(self) -> Dict[str, str]:
        return BRANCH_SUMMARY_QUERIES


class DistributionExtractor(BaseExtractor):
    """Extracts distribution breakdowns (by department, carrier, state, LOB, status) from Salesforce"""
    
    def _get_queries_impl(self) -> Dict[str, str]:
        return DISTRIBUTION_QUERIES

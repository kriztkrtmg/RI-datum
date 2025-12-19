"""SOQL queries for Book of Business data extraction"""

from ETL.Queries.query_registry import (
    BRANCH_SUMMARY_QUERIES,
    DISTRIBUTION_QUERIES,
    CUSTOMER_LONGEVITY_QUERIES
)

__all__ = [
    'BRANCH_SUMMARY_QUERIES',
    'DISTRIBUTION_QUERIES',
    'CUSTOMER_LONGEVITY_QUERIES'
]

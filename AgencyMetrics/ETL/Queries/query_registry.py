"""Query registry - organizes SOQL queries into dictionaries

All query definitions are in sf_queries.py. This file organizes them
into dictionaries for easy access by extractors.
"""

from ETL.Queries.sf_queries import *

BRANCH_SUMMARY_QUERIES = {
    'branch_summary': BRANCH_SUMMARY,
    'new_policies': BRANCH_NEW_POLICIES,
    'cancelled_policies': BRANCH_CANCELLED_POLICIES,
    'renewed_policies': BRANCH_RENEWED_POLICIES,
    'rewritten_policies': BRANCH_REWRITTEN_POLICIES,
    'customers_with_email': BRANCH_CUSTOMERS_WITH_EMAIL,
    'department_breakdown': DEPARTMENT_BREAKDOWN,
    'retained_customers_renewal': RETAINED_CUSTOMERS_RENEWAL,
    'retained_customers_rewrite': RETAINED_CUSTOMERS_REWRITE,
    'lost_customers': LOST_CUSTOMERS,
}


# Distribution queries - breakdowns by department, carrier, state, LOB, status
DISTRIBUTION_QUERIES = {
    'state_distribution': STATE_DISTRIBUTION,
    'carrier_distribution': CARRIER_DISTRIBUTION,
    'lob_distribution': LOB_DISTRIBUTION
}

# Customer longevity queries
CUSTOMER_LONGEVITY_QUERIES = {
    'policies': CUSTOMER_LONGEVITY
}

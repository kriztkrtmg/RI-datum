"""Salesforce loaders for Branch_Metric__c and Distribution_Snapshot__c objects"""

import pandas as pd
from ETL.Base.base_loader import BaseSalesforceBulkLoader


class BranchMetricSalesforceLoader(BaseSalesforceBulkLoader):
    """Loads branch summary metrics into Salesforce Branch_Metric__c object"""

    OBJECT_NAME = 'Branch_Metric__c'
    ID_FIELD = 'Branch_Metric_Id__c'

    COLUMN_MAPPING = {
        'Branch': 'Branch_Name__c',
        'TotalActivePolicies': 'Total_Active_Policies__c',
        'TotalCustomers': 'Total_Customers__c',
        'TotalPremium': 'Total_Premium__c',
        'TotalAnnualizedPremium': 'Total_Annualized_Premium__c',
        'NewPolicies': 'New_Policies_Count__c',
        'CancelledPolicies': 'Cancelled_Policies__c',
        'RenewedPolicies': 'Renew_Policies_Count__c',
        'RewrittenPolicies': 'Rewritten_Policies_Count__c',
        'CustomersWithEmail': 'Customers_With_Email__c',
        'Retained_Customer_Count': 'Retained_Customer_Count__c',
        'LostCustomersCount': 'Lost_Customers_Count__c',
        'Benefits_Customer': 'Benefits_Customer__c',
        'Commercial_Customer': 'Commercial_Customer__c',
        'Personal_Customer': 'Personal_Customer__c',
        'Trucking_Customer': 'Trucking_Customer__c',
        'Benefits_Policies_Count': 'Benefits_Policies_Count__c',
        'Commercial_Policies_Count': 'Commercial_Policies_Count__c',
        'Personal_Policies_Count': 'Personal_Policies_Count__c',
        'Trucking_Policies_Count': 'Trucking_Policies_Count__c',
        'Benefits_Premium': 'Benefits_Premium__c',
        'Commercial_Premium': 'Commercial_Premium__c',
        'Personal_Premium': 'Personal_Premium__c',
        'Trucking_Premium': 'Trucking_Premium__c',
        'Personal_Split_Pct': 'Personal_Split_Percentage__c',
        'Commercial_Split_Pct': 'Commercial_Split_Percentage__c',
        'Trucking_Split_Pct': 'Trucking_Split_Percentage__c',
        'Benefits_Split_Pct': 'Benefits_Split_Percentage__c',
        'Personal_Commercial_Ratio': 'Personal_Commercial_Ratio__c',
        'Personal_Commercial_Trucking_Ratio': 'Personal_Commercial_Trucking_Ratio__c',
        'Avg_Policies_Per_Customer': 'Policies_Per_Customer__c',
        'Avg_Premium_Per_Customer': 'Premium_Per_Customer__c',
        'Avg_Premium_Per_Policy': 'Premium_Per_Policy__c',
        # Metadata
        'snapshot_date': 'Snapshot_Date__c',
        'IsTestData': 'Is_TestData__c',
    }


class DistributionSnapshotSalesforceLoader(BaseSalesforceBulkLoader):
    """Loads distribution breakdown data into Salesforce Distribution_Snapshot__c object"""

    OBJECT_NAME = 'Distribution_Snapshot__c'
    ID_FIELD = 'Distribution_Snapshot_Id__c'

    COLUMN_MAPPING = {
        'branch': 'Branch__c',
        'dimension_type': 'Dimension_Type__c',
        'dimension_value': 'Dimension_Value__c',
        'policy_count': 'Policy_Count__c',
        'initial_premium': 'Initial_Premium__c',
        'customer_count': 'Customer_Count__c',
        'policy_distribution_pct': 'Policy_Distribution_Percentage__c',
        'customer_distribution_pct': 'Account_Distribution_Percentage__c',
        'snapshot_date': 'Snapshot_Date__c',
        'IsTestData': 'Is_TestData__c'
    }

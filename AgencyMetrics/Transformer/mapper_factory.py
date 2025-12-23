class MapperFactory:

    SALESFORCE_BRANCH_SUMMARY_OBJECT_NAME = 'Branch_Metric__c'
    SALESFORCE_DISTRIBUTION_OBJECT_NAME = 'Distribution_Snapshot__c'
    SALESFORCE_BRANCH_SUMMARY_MAPPING = {
        'AveragePoliciesPerCustomer': 'Policies_Per_Customer__c',
        'AveragePremiumPerCustomer': 'Premium_Per_Customer__c',
        'AveragePremiumPerPolicy': 'Premium_Per_Policy__c',
        'BenefitsCustomersCount' : 'Benefits_Customer__c',
        'BenefitsPoliciesCount' : 'Benefits_Policies_Count__c',
        'BenefitsPremium' : 'Benefits_Premium__c',
        'BenefitsSplitPercentage' : 'Benefits_Split_Percentage__c',
        'Branch' : 'Branch_Name__c',
        'CancelledPolicies' : 'Cancelled_Policies__c',
        'CommercialCustomersCount' : 'Commercial_Customer__c',
        'CommercialPoliciesCount' : 'Commercial_Policies_Count__c',
        'CommercialPremium' : 'Commercial_Premium__c',
        'CommercialSplitPercentage' : 'Commercial_Split_Percentage__c',
        'CustomersWithEmail' : 'Customers_With_Email__c',
        'CustomerRetentionRate' : 'Customer_Retention_Rate__c',
        'CustomerLongevity' : 'Customer_Longevity__c',
        'LostCustomersCount': 'Lost_Customers_Count__c',
        'RetainedCustomerCount': 'Retained_Customers_Count__c',
        'NewPolicies' : 'New_Policies_Count__c',
        'PersonalCustomersCount' : 'Personal_Customer__c',
        'PersonalPoliciesCount' : 'Personal_Policies_Count__c',
        'PersonalPremium' : 'Personal_Premium__c',
        'PersonalSplitPercentage' : 'Personal_Split_Percentage__c',
        'RenewedPolicies' : 'Renew_Policies_Count__c',
        'RewrittenPolicies' : 'Rewritten_Policies_Count__c',
        'TotalActivePolicies' : 'Total_Active_Policies__c',
        'TotalAnnualizedPremium' : 'Total_Annualized_Premium__c',
        'TotalCustomers' : 'Total_Customers__c',
        'TotalPremium' : 'Total_Premium__c',
        'TruckingCustomersCount' : 'Trucking_Customer__c',
        'TruckingPoliciesCount' : 'Trucking_Policies_Count__c',
        'TruckingPremium' : 'Trucking_Premium__c',
        'TruckingSplitPercentage' : 'Trucking_Split_Percentage__c',
        'IsTestData' : 'Is_TestData__c',
        'SnapshotDate' : 'Snapshot_Date__c'
    }
    SALESFORCE_DISTRIBUTION_MAPPING = {
        'Branch' : 'Branch__c',
        'DimensionType' : 'Dimension_Type__c',
        'DimensionValue' : 'Dimension_Value__c',
        'TotalPolicies' : 'Policy_Count__c',
        'TotalAnnualizedPremium' : 'Annualized_Premium__c',
        'CustomerDistributionPercentage' : 'Account_Distribution_Percentage__c',
        'PolicyDistributionPercentage' : 'Policy_Distribution_Percentage__c',
        'TotalPremium' : 'Initial_Premium__c',
        'TotalCustomers' : 'Customer_Count__c',
        'IsTestData' : 'Is_TestData__c',
        'SnapshotDate' : 'Snapshot_Date__c'
    }
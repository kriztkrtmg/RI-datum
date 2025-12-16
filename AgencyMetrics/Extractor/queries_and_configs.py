policy_details_soql = '''
    SELECT
        Id,
        VRNA__Policy_Number__c,
        VRNA__Account__c,
        VRNA__Account__r.Name,
        VRNA__Account__r.Type,
        VRNA__Account__r.RecordType.DeveloperName,
        VRNA__Account__r.CreatedDate,
        VRNA__Account__r.VRNA__Email__c,
        VRNA__Status__c,
        VRNA__Department__c,
        VRNA__Policy_Type__c,
        VRNA__Billing_Company__c,
        VRNA__Billing_Company__r.Name,
        VRNA__Policy_Issuing_State_picklist__c,
        VRNA__Annualized_Premium__c,
        VRNA__Initial_Premium_Amount__c,
        VRNA__Effective_Date__c,
        VRNA__Expiration_Date__c,
        VRNA__Cancellation_Date__c,
        VRNA__Primary_Producer__c,
        VRNA__Primary_Producer__r.Name,
        VRNA__Account_Manager__c,
        VRNA__Account_Manager__r.Name,
        VRNA__Superseded_By__c,
        VRNA__Branch__c,
        New_Business_Flag__c,
        Renewal_Flag__c,
        Rewrite_Flag__c,
        Cancelled_Flag__c,
        Active_Policy__c
    FROM VRNA__Policy__c
    WHERE CCV_Policy__c = FALSE
    AND VRNA__Branch__c != NULL
    AND VRNA__Account__r.RecordType.DeveloperName IN (
        'Individual_Account_Customer',
        'Business_Account_Customer'
    )
    AND (
        Active_Policy__c = TRUE
        OR Cancelled_Flag__c = TRUE
    )
    LIMIT 10
'''


required_columns = [
    "Id",
    "VRNA__Policy_Number__c",
    "VRNA__Account__c",
    "VRNA__Account__r_Name",
    "VRNA__Account__r_Type",
    # "VRNA__Account__r_RecordType_DeveloperName",
    # "VRNA__Account__r_CreatedDate",
    # "VRNA__Account__r_VRNA__Email__c",
    "VRNA__Status__c",
    "VRNA__Department__c",
    "VRNA__Policy_Type__c",
    "VRNA__Billing_Company__c",
    "VRNA__Billing_Company__r_Name",
    "VRNA__Policy_Issuing_State_picklist__c",
    "VRNA__Annualized_Premium__c",
    # "VRNA__Initial_Premium_Amount__c",
    "VRNA__Effective_Date__c",
    "VRNA__Expiration_Date__c",
    "VRNA__Cancellation_Date__c",
    "VRNA__Primary_Producer__c",
    "VRNA__Primary_Producer__r_Name",
    # "VRNA__Account_Manager__c",
    # "VRNA__Account_Manager__r_Name",
    # "VRNA__Superseded_By__c",
    "VRNA__Branch__c",
    # "New_Business_Flag__c",
    # "Renewal_Flag__c",
    # "Rewrite_Flag__c",
    # "Cancelled_Flag__c",
    # "Active_Policy__c"
]

field_mapper = {
    "Id" : "policy_id",
    "VRNA__Policy_Number__c" : "policy_number",
    "VRNA__Account__c" : "account_id",
    "VRNA__Account__r_Name" : "account_name",
    "VRNA__Account__r_Type" : "account_type",
    # "VRNA__Account__r_RecordType_DeveloperName" : "account_recordType",
    # "VRNA__Account__r_CreatedDate" : "account_created_date",
    # "VRNA__Account__r_VRNA__Email__c" : "account_email",
    "VRNA__Status__c" : "status",
    "VRNA__Department__c" : "department",
    "VRNA__Policy_Type__c" : "line_of_business",
    "VRNA__Billing_Company__c" : "carrier_id",
    "VRNA__Billing_Company__r_Name" : "carrier_name",
    "VRNA__Policy_Issuing_State_picklist__c" : "state_code",
    "VRNA__Annualized_Premium__c" : "annualized_premium",
    # "VRNA__Initial_Premium_Amount__c" : "initial_premium_",
    "VRNA__Effective_Date__c" : "effective_date",
    "VRNA__Expiration_Date__c" : "expiration_date",
    "VRNA__Cancellation_Date__c" : "cancellation_date",
    "VRNA__Primary_Producer__c" : "agent_id",
    "VRNA__Primary_Producer__r_Name" : "agent_name",
    # "VRNA__Account_Manager__c" : "account_manager_id",
    # "VRNA__Account_Manager__r_Name" : "account_manager_name",
    # "VRNA__Superseded_By__c" : "superseeded_policy_id",
    "VRNA__Branch__c" : "branch",
    # "New_Business_Flag__c" : "is_new_business",
    # "Renewal_Flag__c" : "is_renewal",
    # "Rewrite_Flag__c" : "is_rewrite",
    # "Cancelled_Flag__c" : "is_cancelled",
    # "Active_Policy__c" : "is_active_policy"
}

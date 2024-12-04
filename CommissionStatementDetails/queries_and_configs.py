###-------------------- QUERIES ----------------------------------------------------------------###

commission_statement_details_soql = '''
    SELECT
        Id,
        Comparison_Key__c
    FROM
        Commission_Statement_Details__c
'''

###-------------------- Query 1: Billing -> Policy ---------------------------------------------###
billing_soql = '''
    SELECT
        Id,
        VRAS__Policy__c,
        VRAS__Agency_Commission_Amount__c,
        VRAS__Agency_Percent__c,
        VRAS__Billing_Frequency__c,
        Name,
        VRAS__Billing_Type__c,
        VRAS__Premium_Amount__c,
        VRAS__Primary_Producer__c
    FROM
        AcctSeed__Billing__c
'''
 
###-------------- Query 2: Payable -> Billing --------------------------------------------------###
payable_soql = '''
    SELECT
        Id,
        VRAS__Billing__c,
        VRAS__Policy__c,
        AcctSeed__Accounting_Period__c,
        AcctSeed__Balance__c,
        AcctSeed__Closed_Accounting_Period__c,
        AcctSeed__Paid_Amount__c,
        Name,
        AcctSeed__Payee__c,
        VRAS__Receivable_Status__c
    FROM
        AcctSeed__Account_Payable__c
'''
 
###-------------- Query 3: Payable Line -> Payable ---------------------------------------------###
payable_line_soql = '''
    SELECT
        Id,
        AcctSeed__Account_Payable__c,
        AcctSeed__GL_Account_Variable_3__c,
        Name,
        VRAS__Transaction_Code__c
    FROM
        AcctSeed__Account_Payable_Line__c
'''
 
###-------------- Query 4: Payable - AP Disbursement - Cash Disbursement -----------------------###

ap_disbursement_soql= '''
    SELECT
        Id,
        Name,
        AcctSeed__Disbursement_Period__c,
        AcctSeed__Discount_Amount__c,
        AcctSeed__Net_Amount__c,
        AcctSeed__Paid_Amount__c,
        AcctSeed__Account_Payable__c,
        AcctSeed__Cash_Disbursement__c,
        AcctSeed__Accounting_Period__c,
        AcctSeed__Cash_Disbursement__r.AcctSeed__Description__c,
        AcctSeed__Cash_Disbursement__r.AcctSeed__Disbursement_Date__c,
        AcctSeed__Cash_Disbursement__r.AcctSeed__Payment_Status__c,
        AcctSeed__Cash_Disbursement__r.AcctSeed__Status__c,
        AcctSeed__Cash_Disbursement__r.AcctSeed__Reference__c,
        AcctSeed__Cash_Disbursement__r.AcctSeed__Payee__c
    FROM
        AcctSeed__AP_Disbursement__c
'''
 
###-------------- Query 5: Policy - Commission Rate --------------------------------------------###
commission_rate_soql = '''
    SELECT
        VRNA__Policy__c,
        VRNA__Commission_Percent__c
    FROM
        VRNA__Producer_Sub_Producer_Commission_Rate__c
'''

###-------------- Query 5: Policy - Commission Rate --------------------------------------------###

col_rn_config = {
    "billing" : {
        "Id" : "Billing_Id__c",
        "VRAS__Agency_Commission_Amount__c" : "Billing_Actual_Agency_Commission__c",
        "VRAS__Agency_Percent__c" : "Billing_Agency_Commission_Percent__c",
        "VRAS__Billing_Frequency__c" : "Billing_Billing_Frequency__c",
        "Name" : "Billing_Billing_Number__c",
        "VRAS__Billing_Type__c" : "Billing_Billing_Type__c",
        "VRAS__Premium_Amount__c" : "Billing_Premium_Amount__c",
        "VRAS__Primary_Producer__c" : "Billing_Primary_Producer_Full_Name__c",
        "VRAS__Policy__c" : "Policy_Id__c"
        },
    "payable": {
        "Id" : "Payable_Id__c",
        "VRAS__Billing__c" : "Billing_Id__c",
        "Name" : "Payable_Payable_Name__c",
        "AcctSeed__Accounting_Period__c" : "Payable_Accounting_Period__c",
        "AcctSeed__Balance__c" : "Payable_Balance__c",
        "AcctSeed__Closed_Accounting_Period__c" : "Payable_Closed_Accounting_Period__c",
        "AcctSeed__Paid_Amount__c" : "Payable_Paid_Amount__c",
        "AcctSeed__Payee__c" : "Payable_Payee__c",
        "VRAS__Receivable_Status__c" : "Payable_Receivable_Status__c",
        "VRAS__Policy__c" : "Policy_Id__c"
        },
    "payable_line" : {
        "Id" : "Payable_Line_Id__c",
        "Name" : "Payable_Line_Payable_Line_Name__c",
        "AcctSeed__Account_Payable__c" : "Payable_Id__c",
        "AcctSeed__GL_Account_Variable_3__c" : "Payable_Line_Department__c",
        "VRAS__Transaction_Code__c" : "Payable_Line_Transaction_Code__c"
    },
    "ap_disbursement" : {
        "Id" : "AP_Disbursement_Id__c",
        "Name" : "AP_Disbursement_AP_Disbursement_Name__c",
        "AcctSeed__Account_Payable__c" : "Payable_Id__c",
        "AcctSeed__Cash_Disbursement__c" : "Cash_Disbursement_Id__c",
        "AcctSeed__Cash_Disbursement__r.AcctSeed__Description__c" : "Cash_Disbursement_Description__c",
        "AcctSeed__Cash_Disbursement__r.AcctSeed__Disbursement_Date__c" : "Cash_Disbursement_Disbursement_Date__c",
        "AcctSeed__Cash_Disbursement__r.AcctSeed__Payment_Status__c" : "Cash_Disbursement_Payment_Status__c",
        "AcctSeed__Cash_Disbursement__r.AcctSeed__Status__c" : "Cash_Disbursement_Posting_Status__c",
        "AcctSeed__Cash_Disbursement__r.AcctSeed__Reference__c" : "Cash_Disbursement_Reference__c",
        "AcctSeed__Cash_Disbursement__r.AcctSeed__Payee__c" : "Cash_Disbursement_Payee__c",
        "AcctSeed__Paid_Amount__c" : "AP_Disbursement_Applied_Amount__c",
        "AcctSeed__Accounting_Period__c" : "AP_Disbursement_Accounting_Period__c",
        "AcctSeed__Disbursement_Period__c" : "AP_Disbursement_Disbursement_Period__c",
        "AcctSeed__Discount_Amount__c" : "AP_Disbursement_Discount_Amount__c",
        "AcctSeed__Net_Amount__c" : "AP_Disbursement_Net_Amount__c"

    },
    "commission_rate" : {
        "VRNA__Commission_Percent__c" : "Agent_commission_percent__c",
        "VRNA__Policy__c" : "Policy_Id__c"
    }
}

###-------------- DATAFRAME COLUMN TYPES -------------------------------------------------------###

float_fields = [
    "Billing_Actual_Agency_Commission__c",
    "Billing_Agency_Commission_Percent__c",
    "Billing_Premium_Amount__c",
    "Payable_Balance__c",
    "Payable_Paid_Amount__c",
    "Agent_commission_percent__c",
    "AP_Disbursement_Discount_Amount__c",
    "AP_Disbursement_Net_Amount__c",
    "AP_Disbursement_Applied_Amount__c"
]

date_fields = [
    "Cash_Disbursement_Disbursement_Date__c"
]
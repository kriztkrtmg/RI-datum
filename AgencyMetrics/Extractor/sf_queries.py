"""SOQL queries for Salesforce data extraction"""

# Branch Summary Queries

LOST_CUSTOMERS = """
SELECT 
    Branch__c Branch,
    COUNT(Id) LostCustomers
FROM Account
WHERE Id IN (
    SELECT VRNA__Account__c
    FROM VRNA__Policy__c
    WHERE (VRNA__Expiration_Date__c < TODAY OR VRNA__Cancellation_Date__c < TODAY)
        AND RecordType.Name LIKE 'Written%'
        AND (VRNA__Superseded_By__r.Active_Policy__c = false OR VRNA__Superseded_By__c = null)
        AND CCV_Policy__c = false
        AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
        AND VRNA__Primary_Producer__r.Is_Test_User__c = false
        AND VRNA__Account_Manager__r.Is_Test_User__c = false
        AND Customer_Service_Representative__r.Is_Test_User__c = false
)
AND Id NOT IN (
    SELECT VRNA__Account__c
    FROM VRNA__Policy__c
    WHERE Active_Policy__c = true
        AND (VRNA__Expiration_Date__c >= TODAY OR VRNA__Cancellation_Date__c >= TODAY)
        AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
)
AND VRNA__Account_Manager__r.Is_Test_User__c = false
AND VRNA__Primary_Producer__r.Is_Test_User__c = false
AND Customer_Service_Rep__r.Is_Test_User__c = false
AND Branch__c != null
GROUP BY Branch__c
"""

LOST_CUSTOMERS_TODAY = """
SELECT 
    Branch__c Branch, 
    COUNT(Id) LostCustomersToday
FROM Account 
WHERE Id IN (
    SELECT VRNA__Account__c
    FROM VRNA__Policy__c
    WHERE (VRNA__Expiration_Date__c = TODAY OR VRNA__Cancellation_Date__c = TODAY)
        AND RecordType.Name LIKE 'Written%' 
        AND (VRNA__Superseded_By__r.Active_Policy__c = false OR VRNA__Superseded_By__c = null)  
        AND CCV_Policy__c = false 
        AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
        AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
        AND VRNA__Account_Manager__r.Is_Test_User__c = false 
        AND Customer_Service_Representative__r.Is_Test_User__c = false
)
AND Id NOT IN (
    SELECT VRNA__Account__c 
    FROM VRNA__Policy__c 
    WHERE Active_Policy__c = true
        AND (VRNA__Expiration_Date__c > TODAY OR VRNA__Cancellation_Date__c > TODAY)
        AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
)
AND VRNA__Account_Manager__r.Is_Test_User__c = false
AND VRNA__Primary_Producer__r.Is_Test_User__c = false
AND Customer_Service_Rep__r.Is_Test_User__c = false
AND Branch__c != null
GROUP BY Branch__c 
"""

LOST_CUSTOMERS_THIS_MONTH = """
SELECT 
    Branch__c Branch, 
    COUNT(Id) LostCustomersThisMonth
FROM Account 
WHERE Id IN (
    SELECT VRNA__Account__c
    FROM VRNA__Policy__c
    WHERE (
        (VRNA__Expiration_Date__c >= THIS_MONTH AND VRNA__Expiration_Date__c <= TODAY) 
        OR 
        (VRNA__Cancellation_Date__c >= THIS_MONTH AND VRNA__Cancellation_Date__c <= TODAY)
    )
        AND RecordType.Name LIKE 'Written%' 
        AND (VRNA__Superseded_By__r.Active_Policy__c = false OR VRNA__Superseded_By__c = null)  
        AND CCV_Policy__c = false 
        AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
        AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
        AND VRNA__Account_Manager__r.Is_Test_User__c = false 
        AND Customer_Service_Representative__r.Is_Test_User__c = false
)
AND Id NOT IN (
    SELECT VRNA__Account__c 
    FROM VRNA__Policy__c 
    WHERE Active_Policy__c = true
        AND (VRNA__Expiration_Date__c > TODAY OR VRNA__Cancellation_Date__c > TODAY)
        AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
)
AND VRNA__Account_Manager__r.Is_Test_User__c = false
AND VRNA__Primary_Producer__r.Is_Test_User__c = false
AND Customer_Service_Rep__r.Is_Test_User__c = false
AND Branch__c != null
GROUP BY Branch__c
"""

BRANCH_SUMMARY = """
SELECT
    VRNA__Branch__c Branch,
    COUNT(Id) TotalActivePolicies,
    COUNT_DISTINCT(VRNA__Account__c) TotalCustomers,
    SUM(VRNA__Initial_Premium_Amount__c) TotalPremium,
    SUM(VRNA__Annualized_Premium__c) TotalAnnualizedPremium
FROM VRNA__Policy__c
WHERE 
    VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND RecordType.Name LIKE 'Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN (
        'Pending Cancellation','Written (Sold)','Renewal', 'New','Cancelled','Non-Renewed','Pending','Rewritten', ''
    )
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

BRANCH_SUMMARY_THIS_MONTH = """
SELECT
    VRNA__Branch__c Branch,
    COUNT(Id) ActivePoliciesThisMonth,
    COUNT_DISTINCT(VRNA__Account__c) TotalCustomersThisMonth,
    SUM(VRNA__Initial_Premium_Amount__c) TotalPremiumThisMonth
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Effective_Date__c = THIS_MONTH
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY 
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND VRNA__Record_Type_Code__c LIKE 'Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN (
        'Pending Cancellation','Written (Sold)','Renewal', 'New','Cancelled','Non-Renewed','Pending','Rewritten', ''
    )
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

# New business policies per branch
BRANCH_NEW_POLICIES = """
SELECT
    COUNT(Id) NewPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE 
    VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Status__c IN ('New', 'Cancelled', 'Non-Renewed', 'Pending Cancellation')
    AND VRNA__Agency_Business_Type__c = 'New Business'
    AND Days_Effective__c > 0
    AND VRNA__Expiration_Date__c >= TODAY
    AND VRNA__Effective_Date__c < TODAY 
    AND RecordType.Name LIKE 'Written%' 
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

BRANCH_NEW_POLICIES_THIS_MONTH = """
SELECT
    COUNT(Id) NewPoliciesThisMonth,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE 
    VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Status__c IN ('New', 'Cancelled', 'Non-Renewed', 'Pending Cancellation')
    AND VRNA__Agency_Business_Type__c = 'New Business'
    AND Days_Effective__c > 0
    AND VRNA__Expiration_Date__c >= TODAY
    AND VRNA__Effective_Date__c = THIS_MONTH
    AND VRNA__Effective_Date__c < TODAY
    AND RecordType.Name LIKE 'Written%' 
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

# Customers with email addresses per branch
BRANCH_CUSTOMERS_WITH_EMAIL = """
SELECT
    COUNT_DISTINCT(VRNA__Account__c) CustomersWithEmail,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != null
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND CCV_Policy__c = false
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND RecordType.DeveloperName IN ('Written_PL', 'Written_CL', 'Written_Benefits')
    AND VRNA__Status__c IN ('Pending Cancellation', 'Written (Sold)' , 'Renewal' , 'New', 'Cancelled', 'Non-Renewed', 'Pending', 'Rewritten', '')
    AND VRNA__Account__r.VRNA__Email__c != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

# Cancelled policies per branch (excluding those superseded by written policies)
BRANCH_CANCELLED_POLICIES = """
SELECT
    COUNT(Id) CancelledPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND Cancelled_Flag__c = true
    AND Active_Policy__c = false
    AND (NOT (VRNA__Superseded_By__r.RecordType.DeveloperName LIKE '%Written%'))
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

BRANCH_CANCELLED_POLICIES_TODAY = """
SELECT
    COUNT(Id) CancelledPoliciesToday,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('Cancelled', 'Flat Cancelled', 'Pending Cancellation')
    AND (NOT (VRNA__Superseded_By__r.RecordType.DeveloperName LIKE '%Written%'))
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Cancellation_Date__c = TODAY
GROUP BY VRNA__Branch__c
"""

# Cancelled policies per branch this month
BRANCH_CANCELLED_POLICIES_THIS_MONTH = """
SELECT
    COUNT(Id) CancelledPoliciesThisMonth,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('Cancelled', 'Flat Cancelled', 'Pending Cancellation')
    AND (NOT (VRNA__Superseded_By__r.RecordType.DeveloperName LIKE '%Written%'))
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Cancellation_Date__c = THIS_MONTH
    AND VRNA__Cancellation_Date__c <= TODAY
GROUP BY VRNA__Branch__c
"""

# Renewed policies per branch
BRANCH_RENEWED_POLICIES = """
SELECT
    COUNT(Id) RenewedPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('New', 'Renewal', 'Non-Renewed')
    AND VRNA__Agency_Business_Type__c = 'Renewal'
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND RecordType.DeveloperName IN ('Written_PL', 'Written_CL', 'Written_Benefits')
    AND VRNA__Prior_Expired_Policy__c != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""


BRANCH_RENEWED_POLICIES_THIS_MONTH = """
SELECT
    VRNA__Branch__c Branch,
    COUNT(Id) RenewedPoliciesThisMonth
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Effective_Date__c = THIS_MONTH 
    AND VRNA__Effective_Date__c <= TODAY 
    AND VRNA__Status__c IN ('New', 'Renewal', 'Non-Renewed')
    AND VRNA__Prior_Expired_Policy__c != null
    AND VRNA__Agency_Business_Type__c = 'Renewal'
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND Active_Policy__c = true
    AND RecordType.DeveloperName IN ('Written_PL', 'Written_P_and_C', 'Written_Benefits')
GROUP BY VRNA__Branch__c
"""

# Rewritten policies per branch
BRANCH_REWRITTEN_POLICIES = """
SELECT
    COUNT(Id) RewrittenPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('Renewal', 'Pending Cancellation', 'Non-Renewed', 'Rewritten')
    AND VRNA__Agency_Business_Type__c = 'Rewrite'
    and VRNA__Prior_Expired_Policy__c != null
    and RecordType.DeveloperName IN ('Written_PL', 'Written_CL', 'Written_Benefits')
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

BRANCH_REWRITTEN_POLICIES_THIS_MONTH = """
SELECT 
    VRNA__Branch__c Branch, 
    COUNT(Id) RewrittenPoliciesThisMonth
FROM VRNA__Policy__c 
WHERE Id IN (
    SELECT ParentId 
    FROM VRNA__Policy__History 
    WHERE CreatedDate = THIS_MONTH 
        AND DataType = 'RecordType'
) 
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('Renewal', 'Pending Cancellation', 'Non-Renewed', 'Rewritten')
    AND VRNA__Agency_Business_Type__c = 'Rewrite'
    AND VRNA__Prior_Expired_Policy__c != null
    AND RecordType.DeveloperName IN ('Written_PL', 'Written_CL', 'Written_Benefits')
    AND VRNA__Effective_Date__c <= TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND VRNA__Branch__c != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

# New customers per branch
NEW_CUSTOMERS = """
SELECT 
    VRNA__Branch__c Branch,
    COUNT_DISTINCT(VRNA__Account__c) NewCustomersCount
FROM VRNA__Policy__c 
WHERE New_Business_Flag__c = true
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND (Renewal_Flag__c != true OR Rewrite_Flag__c != true)
    AND RecordType.DeveloperName LIKE '%Written%'
    AND VRNA__Branch__c != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND (
        (VRNA__Account__r.VRNA__Total_Cancelled_Non_Renewed_Policies__c = 1 
         AND VRNA__Account__r.VRNA__Total_In_Force_Benefits_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_CL_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_LOBs__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_PL_Policies__c = 0)
        OR
        (VRNA__Account__r.VRNA__Total_Cancelled_Non_Renewed_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_Benefits_Policies__c = 1 
         AND VRNA__Account__r.VRNA__Total_In_Force_CL_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_LOBs__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_PL_Policies__c = 0)
        OR
        (VRNA__Account__r.VRNA__Total_Cancelled_Non_Renewed_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_Benefits_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_CL_Policies__c = 1 
         AND VRNA__Account__r.VRNA__Total_In_Force_LOBs__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_PL_Policies__c = 0)
        OR
        (VRNA__Account__r.VRNA__Total_Cancelled_Non_Renewed_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_Benefits_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_CL_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_LOBs__c = 1 
         AND VRNA__Account__r.VRNA__Total_In_Force_PL_Policies__c = 0)
        OR
        (VRNA__Account__r.VRNA__Total_Cancelled_Non_Renewed_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_Benefits_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_CL_Policies__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_LOBs__c = 0 
         AND VRNA__Account__r.VRNA__Total_In_Force_PL_Policies__c = 1)
    )
GROUP BY VRNA__Branch__c
"""

NEW_CUSTOMERS_TODAY = """
SELECT 
    VRNA__Branch__c Branch,
    COUNT_DISTINCT(VRNA__Account__c) NewCustomersToday
FROM VRNA__Policy__c 
WHERE New_Business_Flag__c = true
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Effective_Date__c = TODAY
    AND (Renewal_Flag__c != true OR Rewrite_Flag__c != true)
    AND RecordType.DeveloperName LIKE '%Written%'
    AND VRNA__Branch__c != null
    AND VRNA__Account__r.VRNA__Date_First_Policy_Written__c = TODAY
GROUP BY VRNA__Branch__c
"""

NEW_CUSTOMERS_THIS_MONTH = """
SELECT 
    VRNA__Branch__c Branch,
    COUNT_DISTINCT(VRNA__Account__c) NewCustomersThisMonth
FROM VRNA__Policy__c 
WHERE New_Business_Flag__c = true
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Effective_Date__c = THIS_MONTH 
    AND VRNA__Effective_Date__c <= TODAY 
    AND (Renewal_Flag__c != true OR Rewrite_Flag__c != true)
    AND RecordType.DeveloperName LIKE '%Written%'
    AND VRNA__Branch__c != null
    AND VRNA__Account__r.VRNA__Date_First_Policy_Written__c = THIS_MONTH 
    AND VRNA__Account__r.VRNA__Date_First_Policy_Written__c <= TODAY 
GROUP BY VRNA__Branch__c
"""

RETAINED_CUSTOMERS_TODAY = """
SELECT
    VRNA__Branch__c Branch,
    COUNT_DISTINCT(VRNA__Account__c) RetainedCustomersToday
FROM VRNA__Policy__c 
WHERE VRNA__Effective_Date__c < THIS_MONTH
    AND VRNA__Expiration_Date__c >= TODAY
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND RecordType.Name LIKE '%written%'
    AND Active_Policy__c = true
    AND VRNA__Branch__c != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Account__r.RecordType.DeveloperName IN ('Individual_Account_Customer', 'Business_Account_Customer')
GROUP BY VRNA__Branch__c
"""

# Retained Customers Count For Yesterday
RETAINED_CUSTOMERS = """
SELECT 
    Branch_Name__c, 
    Retained_Customers_Count__c
FROM Branch_Metric__c 
WHERE Snapshot_Date__c = YESTERDAY
"""

CUSTOMER_LONGEVITY = """
SELECT 
    VRNA__Account__c,
    VRNA__Branch__c,
    Id,
    VRNA__Effective_Date__c,
    VRNA__Expiration_Date__c,
    VRNA__Cancellation_Date__c
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Account__r.RecordType.DeveloperName IN ('Individual_Account_Customer', 'Business_Account_Customer')
    AND VRNA__Effective_Date__c != null
    AND VRNA__Expiration_Date__c != null
    AND VRNA__Branch__c != null
    AND RecordType.DeveloperName IN ('Written_PL', 'Written_CL', 'Written_Benefits')
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
"""

# Distribution Queries
DEPARTMENT_BREAKDOWN = """
SELECT 
    VRNA__Branch__c Branch,
    VRNA__Department__c DepartmentName,
    COUNT(Id) DeptPolicyCount,
    COUNT_DISTINCT(VRNA__Account__c) DeptCustomerCount,
    SUM(VRNA__Initial_Premium_Amount__c) DeptPremium
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    and RecordType.DeveloperName IN ('Written_PL', 'Written_CL', 'Written_Benefits')
    AND VRNA__Status__c IN ('Pending Cancellation', 'Written (Sold)' , 'Renewal' , 'New', 'Cancelled', 'Non-Renewed', 'Pending', 'Rewritten', '')
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Department__c != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Department__c
"""

STATE_DISTRIBUTION = """
SELECT
    VRNA__Branch__c Branch,
    VRNA__Policy_Issuing_State_picklist__c RiskState,
    COUNT(Id) TotalPolicies,
    SUM(VRNA__Annualized_Premium__c) TotalAnnualizedPremium,
    SUM(VRNA__Initial_Premium_Amount__c) TotalPremium,
    COUNT_DISTINCT(VRNA__Account__c) TotalCustomers
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    and RecordType.DeveloperName IN ('Written_PL', 'Written_CL', 'Written_Benefits')
    AND VRNA__Status__c IN ('Pending Cancellation', 'Written (Sold)' , 'Renewal' , 'New', 'Cancelled', 'Non-Renewed', 'Pending', 'Rewritten', '')
    AND VRNA__Policy_Issuing_State_picklist__c != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Policy_Issuing_State_picklist__c
"""

CARRIER_DISTRIBUTION = """
SELECT
    VRNA__Branch__c Branch,
    VRNA__Billing_Company__r.Name BillingCarrier,
    COUNT(Id) TotalPolicies,
    SUM(VRNA__Annualized_Premium__c) TotalAnnualizedPremium,
    SUM(VRNA__Initial_Premium_Amount__c) TotalPremium,
    COUNT_DISTINCT(VRNA__Account__c) TotalCustomers
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    and RecordType.DeveloperName IN ('Written_PL', 'Written_CL', 'Written_Benefits')
    AND VRNA__Status__c IN ('Pending Cancellation', 'Written (Sold)' , 'Renewal' , 'New', 'Cancelled', 'Non-Renewed', 'Pending', 'Rewritten', '')
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Branch__c != null
    AND VRNA__Billing_Company__r.Name != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Billing_Company__r.Name
"""

LOB_DISTRIBUTION = """
SELECT
    VRNA__Branch__c Branch,
    VRNA__Policy_Type__c LineofBusiness,
    COUNT(Id) TotalPolicies,
    SUM(VRNA__Annualized_Premium__c) TotalAnnualizedPremium,
    SUM(VRNA__Initial_Premium_Amount__c) TotalPremium,
    COUNT_DISTINCT(VRNA__Account__c) TotalCustomers
FROM VRNA__Policy__c
WHERE VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    and RecordType.DeveloperName IN ('Written_PL', 'Written_CL', 'Written_Benefits')
    AND VRNA__Status__c IN ('Pending Cancellation', 'Written (Sold)' , 'Renewal' , 'New', 'Cancelled', 'Non-Renewed', 'Pending', 'Rewritten', '')
    AND CCV_Policy__c = false
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Branch__c != null
    AND VRNA__Policy_Type__c != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Policy_Type__c
"""
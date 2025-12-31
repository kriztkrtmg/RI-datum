"""SOQL queries for Salesforce data extraction"""

# Branch Summary Queries

LOST_CUSTOMERS = """
SELECT 
    Branch__c Branch,
    COUNT_DISTINCT(Id) LostCustomers
FROM Account
WHERE Type LIKE '%Former_Customer%'
  AND Id IN (
      SELECT VRNA__Account__c
      FROM VRNA__Policy__c
      WHERE VRNA__Status__c IN ('Expired', 'Cancelled', 'Non-Renewed')
        AND VRNA__Account__c != null
         AND VRNA__Primary_Producer__r.Is_Test_User__c = false
        AND VRNA__Account_Manager__r.Is_Test_User__c = false
        AND Customer_Service_Representative__r.Is_Test_User__c = false
    )
  AND Id NOT IN (
      SELECT VRNA__Account__c
      FROM VRNA__Policy__c
      WHERE Active_Policy__c = true
        AND VRNA__Account__c != null
        AND VRNA__Primary_Producer__r.Is_Test_User__c = false
        AND VRNA__Account_Manager__r.Is_Test_User__c = false
        AND Customer_Service_Representative__r.Is_Test_User__c = false
  )
  AND Branch__c != null
GROUP BY Branch__c
"""

LOST_CUSTOMERS_TODAY = """
    SELECT Branch__c Branch,
       COUNT(Id) LostCustomersToday
FROM Account
WHERE Branch__c != null
AND Id IN (
    SELECT VRNA__Account__c
    FROM VRNA__Policy__c
    WHERE VRNA__Account__c != null
    AND (VRNA__Expiration_Date__c = TODAY OR VRNA__Cancellation_Date__c = TODAY)
    AND VRNA__Superseded_By__c = null
    AND CCV_Policy__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
)
AND Id NOT IN (
    SELECT VRNA__Account__c
    FROM VRNA__Policy__c
    WHERE VRNA__Account__c != null
    AND Active_Policy__c = true
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
)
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
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = FALSE
    AND Active_Policy__c = TRUE
    AND (VRNA__Initial_Premium_Amount__c != NULL OR VRNA__Annualized_Premium__c != NULL)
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
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = FALSE
    AND Active_Policy__c = TRUE
    AND New_Business_Flag__c = TRUE
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

BRANCH_NEW_POLICIES_TODAY = """
SELECT
    COUNT(Id) NewPoliciesToday,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = FALSE
    AND Active_Policy__c = TRUE
    AND New_Business_Flag__c = TRUE
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Effective_Date__c  = TODAY
GROUP BY VRNA__Branch__c

"""
# Customers with email addresses per branch
BRANCH_CUSTOMERS_WITH_EMAIL = """
SELECT
    COUNT_DISTINCT(VRNA__Account__c) CustomersWithEmail,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = FALSE
    AND Active_Policy__c = TRUE
    AND VRNA__Account__r.VRNA__Email__c != NULL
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
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = FALSE
    AND Cancelled_Flag__c = TRUE
    AND Active_Policy__c = FALSE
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
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = FALSE
    AND VRNA__Status__c  in ('Cancelled' ,'Flat Cancelled' ,'Pending Cancellation' )
    AND (NOT (VRNA__Superseded_By__r.RecordType.DeveloperName LIKE '%Written%'))
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND (VRNA__Package_Type__c = 'Monoline' or VRNA__Package_Type__c = 'Package Parent')
    AND  VRNA__Cancellation_Date__c  = TODAY
GROUP BY VRNA__Branch__c
"""

# Renewed policies per branch
BRANCH_RENEWED_POLICIES = """
SELECT
    COUNT(Id) RenewedPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = FALSE
    AND Renewal_Flag__c = TRUE
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

BRANCH_RENEWED_POLICIES_TODAY = """
SELECT VRNA__Branch__c Branch,
COUNT(Id) RenewedPoliciesToday
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = FALSE
    AND VRNA__Effective_Date__c = TODAY
 AND VRNA__Status__c in ('New', 'Renewal', 'Non-Renewed')
 AND VRNA__Prior_Expired_Policy__c != null
 AND VRNA__Agency_Business_Type__c = 'Renewal'
     AND VRNA__Primary_Producer__r.Is_Test_User__c = false
     AND VRNA__Account_Manager__r.Is_Test_User__c = false
     AND Customer_Service_Representative__r.Is_Test_User__c = false
 AND (VRNA__Package_Type__c = 'Monoline' or VRNA__Package_Type__c = 'Package Parent')
 AND Active_Policy__c = true 
 AND RecordType.DeveloperName in ('Written_PL', 'Written_P_and_C', 'Written_Benefits')
 GROUP BY VRNA__Branch__c
"""
# Rewritten policies per branch
BRANCH_REWRITTEN_POLICIES = """
SELECT
    COUNT(Id) RewrittenPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = false
    AND Rewrite_Flag__c = TRUE
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

BRANCH_REWRITTEN_POLICIES_TODAY = """
SELECT VRNA__Branch__c Branch,
    COUNT(Id) RewrittenPoliciesToday
FROM VRNA__Policy__c
WHERE Id IN (
    SELECT ParentId
    FROM VRNA__Policy__History
    WHERE CreatedDate = TODAY
      AND DataType = 'RecordType'
)
AND Rewrite_Flag__c = TRUE
AND VRNA__Primary_Producer__r.Is_Test_User__c = FALSE
AND VRNA__Account_Manager__r.Is_Test_User__c = FALSE
AND Customer_Service_Representative__r.Is_Test_User__c = FALSE
GROUP BY VRNA__Branch__c
"""
#new customers per branch
NEW_CUSTOMERS = """
SELECT 
    VRNA__Branch__c Branch,
    COUNT_DISTINCT(VRNA__Account__c) NewCustomersCount
FROM VRNA__Policy__c 
WHERE New_Business_Flag__c = true
  AND (Renewal_Flag__c != true OR Rewrite_Flag__c != true)
  AND RecordType.DeveloperName like '%Written%'
  AND VRNA__Branch__c != NULL
     AND VRNA__Primary_Producer__r.Is_Test_User__c = false
     AND VRNA__Account_Manager__r.Is_Test_User__c = false
     AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

NEW_CUSTOMERS_TODAY = """
SELECT 
    VRNA__Branch__c Branch,
    COUNT_DISTINCT(VRNA__Account__c) NewCustomersToday
FROM VRNA__Policy__c 
WHERE New_Business_Flag__c = true
     AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Effective_Date__c = TODAY   
    AND (Renewal_Flag__c != true OR Rewrite_Flag__c != true)
    AND RecordType.DeveloperName like '%Written%'
    AND VRNA__Branch__c != NULL
    AND VRNA__Account__r.VRNA__Date_First_Policy_Written__c = TODAY 
GROUP BY VRNA__Branch__c
"""


RETAINED_CUSTOMERS_TODAY = """
SELECT VRNA__Branch__c Branch, COUNT_DISTINCT(VRNA__Account__c) RetainedCustomersToday
from VRNA__Policy__c 
WHERE VRNA__Effective_Date__c < THIS_MONTH   
    AND VRNA__Expiration_Date__c >= TODAY 
    AND RecordType.Name like '%written%' 
    AND Active_Policy__c = true 
    AND VRNA__Branch__c != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Account__r.RecordType.DeveloperName IN ('Individual_Account_Customer', 'Business_Account_Customer')
GROUP BY VRNA__Branch__c 
"""

#Retained Customers Count For Yesterday
RETAINED_CUSTOMERS = """
SELECT VRNA__Branch__c Branch, COUNT_DISTINCT(VRNA__Account__c) RetainedCustomers
from VRNA__Policy__c 
WHERE VRNA__Effective_Date__c < THIS_MONTH   
    AND VRNA__Expiration_Date__c > LAST_MONTH 
    AND RecordType.Name like '%written%' 
    AND VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c 
"""

##temporary limit here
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
    AND VRNA__Account__r.RecordType.DeveloperName IN ('Individual_Account_Customer', 'Business_Account_Customer')
    AND VRNA__Effective_Date__c != null
    AND VRNA__Expiration_Date__c != null
    AND VRNA__Branch__c != null
    AND RecordType.DeveloperName in ('Written_PL', 'Written_CL', 'Written_Benefits')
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
WHERE Active_Policy__c = true
    AND CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Department__c != null
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Department__c
"""

STATE_DISTRIBUTION = """
SELECT VRNA__Branch__c Branch, VRNA__Policy_Issuing_State_picklist__c RiskState,
COUNT(Id) TotalPolicies,
SUM(VRNA__Annualized_Premium__c) TotalAnnualizedPremium,
SUM(VRNA__Initial_Premium_Amount__c) TotalPremium,
COUNT_DISTINCT(VRNA__Account__c) TotalCustomers
FROM VRNA__Policy__c
WHERE Active_Policy__c = true
AND CCV_Policy__c = false
AND VRNA__Branch__c != null
AND VRNA__Policy_Issuing_State_picklist__c != null
     AND VRNA__Primary_Producer__r.Is_Test_User__c = false
     AND VRNA__Account_Manager__r.Is_Test_User__c = false
     AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Policy_Issuing_State_picklist__c
"""

CARRIER_DISTRIBUTION = """
SELECT VRNA__Branch__c Branch, VRNA__Billing_Company__r.Name BillingCarrier,
COUNT(Id) TotalPolicies,
SUM(VRNA__Annualized_Premium__c) TotalAnnualizedPremium,
SUM(VRNA__Initial_Premium_Amount__c) TotalPremium,
COUNT_DISTINCT(VRNA__Account__c) TotalCustomers
FROM VRNA__Policy__c
WHERE Active_Policy__c = true
AND CCV_Policy__c = false
AND VRNA__Branch__c != null
AND VRNA__Billing_Company__r.Name != null
     AND VRNA__Primary_Producer__r.Is_Test_User__c = false
     AND VRNA__Account_Manager__r.Is_Test_User__c = false
     AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Billing_Company__r.Name
"""

LOB_DISTRIBUTION = """
SELECT VRNA__Branch__c Branch, VRNA__Policy_Type__c LineofBusiness,
COUNT(Id) TotalPolicies,
SUM(VRNA__Annualized_Premium__c) TotalAnnualizedPremium,
SUM(VRNA__Initial_Premium_Amount__c) TotalPremium,
COUNT_DISTINCT(VRNA__Account__c) TotalCustomers
FROM VRNA__Policy__c
WHERE Active_Policy__c = true
AND CCV_Policy__c = false
AND VRNA__Branch__c != null
AND VRNA__Policy_Type__c != null
     AND VRNA__Primary_Producer__r.Is_Test_User__c = false
     AND VRNA__Account_Manager__r.Is_Test_User__c = false
     AND Customer_Service_Representative__r.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Policy_Type__c
"""


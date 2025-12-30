"""SOQL queries for Salesforce data extraction"""

# Branch Summary Queries

LOST_CUSTOMERS = """
SELECT 
    Branch__c Branch,
    COUNT_DISTINCT(Id) LostCustomersCount
FROM Account
WHERE Type LIKE '%Former_Customer%'
  AND Id IN (
      SELECT VRNA__Account__c
      FROM VRNA__Policy__c
      WHERE VRNA__Status__c IN ('Expired', 'Cancelled', 'Non-Renewed')
        AND VRNA__Account__c != null
  )
  AND Id NOT IN (
      SELECT VRNA__Account__c
      FROM VRNA__Policy__c
      WHERE Active_Policy__c = true
        AND VRNA__Account__c != null
  )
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
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = FALSE
    AND Active_Policy__c = TRUE
    AND (VRNA__Initial_Premium_Amount__c != NULL OR VRNA__Annualized_Premium__c != NULL)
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
GROUP BY VRNA__Branch__c
"""

# Rewritten policies per branch
BRANCH_REWRITTEN_POLICIES = """
SELECT
    COUNT(Id) RewrittenPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != NULL
    AND CCV_Policy__c = FALSE
    AND Rewrite_Flag__c = TRUE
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
GROUP BY VRNA__Branch__c
"""


RETAINED_CUSTOMERS_REWRITE = """
SELECT
    VRNA__Branch__c Branch,
    COUNT_DISTINCT(VRNA__Account__c) RetainedCustomersRewrite
FROM VRNA__Policy__c
WHERE
    CCV_Policy__c = FALSE
    AND VRNA__Branch__c != NULL
    AND VRNA__Account__r.RecordType.DeveloperName IN ('Individual_Account_Customer', 'Business_Account_Customer')
    AND Rewrite_Flag__c = TRUE
    AND VRNA__Superseded_By__c = NULL
GROUP BY VRNA__Branch__c
"""

RETAINED_CUSTOMERS_RENEWAL = """
SELECT
    VRNA__Branch__c Branch,
    COUNT_DISTINCT(VRNA__Account__c) RetainedCustomersRenewal
FROM VRNA__Policy__c
WHERE
    CCV_Policy__c = FALSE
    AND VRNA__Branch__c != NULL
    AND VRNA__Account__r.RecordType.DeveloperName IN ('Individual_Account_Customer', 'Business_Account_Customer')
    AND Renewal_Flag__c = TRUE
    AND VRNA__Superseded_By__c = NULL
GROUP BY VRNA__Branch__c
ORDER BY VRNA__Branch__c ASC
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
    AND VRNA__Account__r.RecordType.DeveloperName IN ('Individual_Account_Customer', 'Business_Account_Customer')
    AND VRNA__Effective_Date__c != null
    AND VRNA__Expiration_Date__c != null
    AND VRNA__Branch__c != null
    AND RecordType.DeveloperName in ('Written_PL', 'Written_CL', 'Written_Benefits')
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
GROUP BY VRNA__Branch__c, VRNA__Policy_Type__c
"""


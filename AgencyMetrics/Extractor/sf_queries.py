"""SOQL queries for Salesforce data extraction"""

# Branch Summary Queries
#NOT USED
LOST_CUSTOMERS = """
SELECT 
    Branch__c Branch,
    COUNT(Id) LostCustomers
FROM Account
WHERE Id IN (
    SELECT VRNA__Account__c
    FROM VRNA__Policy__c
    WHERE CCV_Policy__c = false
        AND VRNA__Branch__c != null
        AND (VRNA__Expiration_Date__c < TODAY OR VRNA__Cancellation_Date__c < TODAY)
        AND RecordType.DeveloperName LIKE 'Written%'
        AND (VRNA__Superseded_By__r.Active_Policy__c = false OR VRNA__Superseded_By__c = null)
        AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
        AND VRNA__Account_Manager__r.Is_Test_User__c = false
        AND Customer_Service_Representative__r.Is_Test_User__c = false
        AND VRNA__Primary_Producer__r.Is_Test_User__c = false
)
AND Id NOT IN (
    SELECT VRNA__Account__c
    FROM VRNA__Policy__c
    WHERE CCV_Policy__c = false
        AND VRNA__Branch__c != null
        AND VRNA__Effective_Date__c < TODAY
        AND VRNA__Expiration_Date__c >= TODAY
        AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
        AND RecordType.DeveloperName LIKE 'Written%'
        AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
        AND VRNA__Status__c IN ('Pending Cancellation','Written (Sold)','Renewal', 'New','Cancelled','Non-Renewed','Pending','Rewritten', '')
        AND VRNA__Account_Manager__r.Is_Test_User__c = false
        AND Customer_Service_Representative__r.Is_Test_User__c = false
        AND VRNA__Primary_Producer__r.Is_Test_User__c = false

)
AND VRNA__Account_Manager__r.Is_Test_User__c = false
AND VRNA__Primary_Producer__r.Is_Test_User__c = false
AND Customer_Service_Rep__r.Is_Test_User__c = false
AND CreatedBy.Is_Test_User__c = false
AND Branch__c != null
GROUP BY Branch__c
"""
#USER FOR LOST CUSTOMER EVERY MONTH
LOST_CUSTOMERS_THIS_MONTH = """
SELECT 
    Branch__c Branch, 
    COUNT(Id) LostCustomersThisMonth
FROM Account 
WHERE Id IN (
    SELECT VRNA__Account__c
    FROM VRNA__Policy__c
    WHERE CCV_Policy__c = false
        AND VRNA__Branch__c != null
        AND (
            (VRNA__Expiration_Date__c = THIS_MONTH AND VRNA__Expiration_Date__c <= TODAY) 
            OR 
            (VRNA__Cancellation_Date__c = THIS_MONTH AND VRNA__Cancellation_Date__c <= TODAY)
        )
        AND (
            VRNA__Superseded_By__c = null
            OR VRNA__Superseded_By__r.VRNA__Status__c NOT IN (
                'New', 'Renewal', 'Pending', 'Pending Cancellation',
                'Non-Renewed', 'Written (Sold)', 'Rewritten'
            )
        )
        AND RecordType.DeveloperName LIKE 'Written%'
        AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
        AND VRNA__Account_Manager__r.Is_Test_User__c = false 
        AND Customer_Service_Representative__r.Is_Test_User__c = false
        AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
)
AND Id NOT IN (
    SELECT VRNA__Account__c 
    FROM VRNA__Policy__c 
    WHERE CCV_Policy__c = false
        AND VRNA__Branch__c != null
        AND VRNA__Effective_Date__c < TODAY
        AND VRNA__Expiration_Date__c > TODAY
        AND (VRNA__Cancellation_Date__c > TODAY OR VRNA__Cancellation_Date__c = null)
        AND RecordType.DeveloperName LIKE 'Written%'
        AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
        AND VRNA__Status__c IN ('Pending Cancellation','Written (Sold)','Renewal','New','Cancelled','Non-Renewed','Pending','Rewritten','')
        AND VRNA__Account_Manager__r.Is_Test_User__c = false 
        AND Customer_Service_Representative__r.Is_Test_User__c = false
        AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
        AND CreatedBy.Is_Test_User__c = false 
)
AND Branch__c != null
GROUP BY Branch__c
"""
#USED FOR ACTIVE POLICIES, PREMIUM AND CUSTOMERS
BRANCH_SUMMARY = """
SELECT 
    VRNA__Branch__c Branch, 
    COUNT(Id) TotalActivePolicies, 
    COUNT_DISTINCT(VRNA__Account__c) TotalCustomers, 
    SUM(VRNA__Initial_Premium_Amount__c) TotalInitialPremium, 
    SUM(Calculated_Annualized_Premium__c) TotalAnnualizedPremium 
FROM VRNA__Policy__c 
WHERE CCV_Policy__c = false 
    AND VRNA__Branch__c != null 
    AND VRNA__Effective_Date__c < TODAY 
    AND VRNA__Expiration_Date__c >= TODAY 
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null) 
    AND RecordType.DeveloperName LIKE 'Written%' 
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent') 
    AND VRNA__Status__c IN ('Pending Cancellation','Written (Sold)','Renewal', 'New','Cancelled','Non-Renewed','Pending','Rewritten', '') 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false 
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND CreatedBy.Is_Test_User__c = false 
GROUP BY VRNA__Branch__c 
"""
#NOT NEEDED
BRANCH_SUMMARY_THIS_MONTH = """
SELECT
    VRNA__Branch__c Branch,
    COUNT(Id) ActivePoliciesThisMonth,
    COUNT_DISTINCT(VRNA__Account__c) TotalCustomersThisMonth,
    SUM(VRNA__Initial_Premium_Amount__c) TotalInitialPremiumThisMonth
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Effective_Date__c = THIS_MONTH
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY 
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('Pending Cancellation','Written (Sold)','Renewal', 'New','Cancelled','Non-Renewed','Pending','Rewritten', '')
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND CreatedBy.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

# New business policies per branch
#not used
BRANCH_NEW_POLICIES = """
SELECT
    COUNT(Id) NewPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND Days_Effective__c > 0
    AND VRNA__Expiration_Date__c >= TODAY
    AND VRNA__Effective_Date__c < TODAY 
    AND VRNA__Agency_Business_Type__c = 'New Business'
    AND RecordType.DeveloperName LIKE 'Written%' 
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('New', 'Cancelled', 'Non-Renewed', 'Pending Cancellation')
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
GROUP BY VRNA__Branch__c
"""
#This month total new policies
BRANCH_NEW_POLICIES_THIS_MONTH = """
SELECT
    COUNT(Id) NewPoliciesThisMonth,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND Days_Effective__c > 0
    AND VRNA__Expiration_Date__c >= TODAY
    AND VRNA__Effective_Date__c = THIS_MONTH
    AND VRNA__Agency_Business_Type__c = 'New Business'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Status__c IN ('New', 'Cancelled', 'Non-Renewed', 'Pending Cancellation')
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND CreatedBy.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

#LOST POLICIES CALCULTED EVERY MONTH
BRANCH_LOST_POLICIES_THIS_MONTH="""
    SELECT COUNT(Id) LostPoliciesThisMonth, VRNA__Branch__c Branch
        FROM VRNA__Policy__c  
    WHERE CCV_Policy__c = false  
        AND VRNA__Branch__c != null  
        AND VRNA__Superseded_By__c = null  
        AND VRNA__Package_Type__c IN ('Monoline', 'Package Parent')  
        AND Lost_Date__c = THIS_MONTH  
        AND RecordType.DeveloperName IN ( 'Remarket_Basic_Benefits', 'Remarket_P_C', 'Remarket_PL', 'Written_Benefits', 'Written_P_and_C', 'Written_PL' )  
        AND VRNA__Account_Manager__r.Is_Test_User__c = false  
        AND Customer_Service_Representative__r.Is_Test_User__c = false  
        AND VRNA__Primary_Producer__r.Is_Test_User__c = false  
        AND CreatedBy.Is_Test_User__c = false  
    GROUP BY VRNA__Branch__c 
"""

#FOR RETAINED CUSTOMER TO BE CALCULATED ONLY ON 15TH
BRANCH_LOST_POLICIES_LAST_MONTH = """
    SELECT COUNT(Id) LostPoliciesLastMonth, VRNA__Branch__c Branch
        FROM VRNA__Policy__c  
    WHERE CCV_Policy__c = false  
        AND VRNA__Branch__c != null  
        AND VRNA__Superseded_By__c = null  
        AND VRNA__Package_Type__c IN ('Monoline', 'Package Parent')  
        AND Lost_Date__c = LAST_MONTH  
        AND RecordType.DeveloperName IN ( 'Remarket_Basic_Benefits', 'Remarket_P_C', 'Remarket_PL', 'Written_Benefits', 'Written_P_and_C', 'Written_PL' )  
        AND VRNA__Account_Manager__r.Is_Test_User__c = false  
        AND Customer_Service_Representative__r.Is_Test_User__c = false  
        AND VRNA__Primary_Producer__r.Is_Test_User__c = false  
        AND CreatedBy.Is_Test_User__c = false  
    GROUP BY VRNA__Branch__c """

# Customers with email addresses per branch
BRANCH_CUSTOMERS_WITH_EMAIL = """
SELECT
    COUNT_DISTINCT(VRNA__Account__c) CustomersWithEmail,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('Pending Cancellation', 'Written (Sold)' , 'Renewal' , 'New', 'Cancelled', 'Non-Renewed', 'Pending', 'Rewritten', '')
    AND VRNA__Account__r.VRNA__Email__c != null
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND CreatedBy.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

# Cancelled policies per branch (excluding those superseded by written policies)
# BRANCH_CANCELLED_POLICIES = """
# SELECT
#     COUNT(Id) CancelledPolicies,
#     VRNA__Branch__c Branch
# FROM VRNA__Policy__c
# WHERE CCV_Policy__c = false
#     AND VRNA__Branch__c != null
#     AND VRNA__Cancellation_Date__c != null
#     AND VRNA__Cancellation_Date__c <= TODAY
#     AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
#     AND (NOT (VRNA__Superseded_By__r.RecordType.DeveloperName LIKE '%Written%'))
#     AND VRNA__Status__c IN ('Cancelled', 'Flat Cancelled', 'Pending Cancellation')
#     AND VRNA__Account_Manager__r.Is_Test_User__c = false 
#     AND Customer_Service_Representative__r.Is_Test_User__c = false
#     AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
# GROUP BY VRNA__Branch__c
# """

# BRANCH_CANCELLED_POLICIES_TODAY = """
# SELECT
#     COUNT(Id) CancelledPoliciesToday,
#     VRNA__Branch__c Branch
# FROM VRNA__Policy__c
# WHERE VRNA__Branch__c != null
#     AND CCV_Policy__c = false
#     AND VRNA__Cancellation_Date__c = TODAY
#     AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
#     AND (NOT (VRNA__Superseded_By__r.RecordType.DeveloperName LIKE '%Written%'))
#     AND VRNA__Status__c IN ('Cancelled', 'Flat Cancelled', 'Pending Cancellation')
#     AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
#     AND VRNA__Account_Manager__r.Is_Test_User__c = false 
#     AND Customer_Service_Representative__r.Is_Test_User__c = false
# GROUP BY VRNA__Branch__c
# """

# Pure Cancelled Policies This month
BRANCH_CANCELLED_POLICIES_THIS_MONTH = """
SELECT
    COUNT(Id) CancelledPoliciesThisMonth,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Cancellation_Date__c = THIS_MONTH
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND (NOT (VRNA__Superseded_By__r.RecordType.DeveloperName LIKE '%Written%'))
    AND VRNA__Status__c = 'Cancelled'
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND CreatedBy.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

# Renewed policies per branch
#NOT USED
BRANCH_RENEWED_POLICIES = """
SELECT
    COUNT(Id) RenewedPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE VRNA__Branch__c != null
    AND CCV_Policy__c = false
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND VRNA__Agency_Business_Type__c = 'Renewal'
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('New', 'Renewal', 'Non-Renewed')
    AND VRNA__Prior_Expired_Policy__c != null
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
GROUP BY VRNA__Branch__c
"""

#mapped to the daily cancelled policies__C
BRANCH_EXPIRING_POLICIES_THIS_MONTH = """SELECT
    COUNT(Id) ExpiringPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Expiration_Date__c != null
    AND VRNA__Expiration_Date__c = THIS_MONTH
    AND VRNA__Expiration_Date__c >= TODAY
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND RecordType.DeveloperName LIKE '%Written%'
    AND VRNA__Status__c IN ('Written (Sold)', 'Renewal', 'New', 'Pending', 'Rewritten', '')
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND CreatedBy.Is_Test_User__c = false 
GROUP BY VRNA__Branch__c """

#RENEWED POLICIES THIS MONTH
BRANCH_RENEWED_POLICIES_THIS_MONTH = """
SELECT
    VRNA__Branch__c Branch,
    COUNT(Id) RenewedPoliciesThisMonth
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Effective_Date__c = THIS_MONTH 
    AND VRNA__Effective_Date__c <= TODAY 
    AND VRNA__Prior_Expired_Policy__c != null
    AND VRNA__Agency_Business_Type__c = 'Renewal'
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Status__c IN ('New', 'Renewal', 'Non-Renewed')
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND CreatedBy.Is_Test_User__c = false 
GROUP BY VRNA__Branch__c
"""

# Rewritten policies per branch
#not used
BRANCH_REWRITTEN_POLICIES = """
SELECT
    COUNT(Id) RewrittenPolicies,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND VRNA__Agency_Business_Type__c = 'Rewrite'
    AND VRNA__Prior_Expired_Policy__c != null
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('Renewal', 'Pending Cancellation', 'Non-Renewed', 'Rewritten')
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
GROUP BY VRNA__Branch__c
"""

#Cancelled Saved
BRANCH_REWRITTEN_POLICIES_THIS_MONTH = """
SELECT
    COUNT(Id) RewrittenPoliciesThisMonth,
    VRNA__Branch__c Branch
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Cancellation_Date__c = THIS_MONTH
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND (VRNA__Superseded_By__r.RecordType.DeveloperName LIKE '%Written%')
    AND VRNA__Status__c IN ('Cancelled', 'Flat Cancelled', 'Pending Cancellation')
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND CreatedBy.Is_Test_User__c = false
GROUP BY VRNA__Branch__c
"""

# New customers per branch
#NOT USED
NEW_CUSTOMERS = """
SELECT 
    VRNA__Branch__c Branch,
    COUNT_DISTINCT(VRNA__Account__c) NewCustomersCount
FROM VRNA__Policy__c 
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND Days_Effective__c > 0
    AND VRNA__Expiration_Date__c >= TODAY
    AND VRNA__Effective_Date__c < TODAY 
    AND VRNA__Agency_Business_Type__c = 'New Business'
    AND RecordType.DeveloperName LIKE 'Written%' 
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('New', 'Cancelled', 'Non-Renewed', 'Pending Cancellation')
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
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


NEW_CUSTOMERS_THIS_MONTH = """
SELECT 
    VRNA__Branch__c Branch,
    COUNT_DISTINCT(VRNA__Account__c) NewCustomersThisMonth
FROM VRNA__Policy__c 
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND Days_Effective__c > 0
    AND VRNA__Effective_Date__c = THIS_MONTH 
    AND VRNA__Expiration_Date__c >= TODAY
    AND VRNA__Agency_Business_Type__c = 'New Business'
    AND RecordType.DeveloperName LIKE '%Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('New', 'Cancelled', 'Non-Renewed', 'Pending Cancellation')
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false 
    AND CreatedBy.Is_Test_User__c = false 
    AND VRNA__Account__r.VRNA__Date_First_Policy_Written__c = THIS_MONTH 
GROUP BY VRNA__Branch__c
"""

# Retained Customers Count from yesterday's snapshot (propagates the most recent 15th calculation)
RETAINED_CUSTOMERS_YESTERDAY = """
SELECT
    Branch_Name__c,
    Retained_Customers_Count__c,
    Customer_Retention_Rate__c
FROM Branch_Metric__c
WHERE Snapshot_Date__c = YESTERDAY
"""

# Total Active Customers Last Month
ACTIVE_CUSTOMERS_LAST_MONTH = """
SELECT Branch_Name__c, 
    Total_Customers__c
FROM Branch_Metric__c 
WHERE IsLatestLastMonth__c = true
"""

# Total Active Policies at end of last month (used for retained customer calculation on 15th)
ACTIVE_POLICIES_LAST_MONTH_END = """
SELECT Branch_Name__c,
    Total_Active_Policies__c,Snapshot_Date__c
FROM Branch_Metric__c
WHERE IsLastDayOfMonth__c  = true 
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
    AND VRNA__Branch__c != null
    AND VRNA__Effective_Date__c != null
    AND VRNA__Expiration_Date__c != null
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Account__r.RecordType.DeveloperName IN ('Individual_Account_Customer', 'Business_Account_Customer')
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
"""

# Distribution Queries
DEPARTMENT_BREAKDOWN = """
SELECT 
    VRNA__Branch__c Branch,
    VRNA__Department__c DepartmentName,
    COUNT(Id) DeptPolicyCount,
    COUNT_DISTINCT(VRNA__Account__c) DeptCustomerCount,
    SUM(Calculated_Annualized_Premium__c) DeptPremium
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Department__c != null
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('Pending Cancellation', 'Written (Sold)' , 'Renewal' , 'New', 'Cancelled', 'Non-Renewed', 'Pending', 'Rewritten', '')
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND VRNA__Account_Manager__r.Is_Test_User__c = false
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND CreatedBy.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Department__c
"""

STATE_DISTRIBUTION = """
SELECT
    VRNA__Branch__c Branch,
    VRNA__Policy_Issuing_State_picklist__c RiskState,
    COUNT(Id) TotalPolicies,
    SUM(Calculated_Annualized_Premium__c) TotalAnnualizedPremium,
    SUM(VRNA__Initial_Premium_Amount__c) TotalInitialPremium,
    COUNT_DISTINCT(VRNA__Account__c) TotalCustomers
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Policy_Issuing_State_picklist__c != null
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('Pending Cancellation', 'Written (Sold)' , 'Renewal' , 'New', 'Cancelled', 'Non-Renewed', 'Pending', 'Rewritten', '')
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND CreatedBy.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Policy_Issuing_State_picklist__c
"""

CARRIER_DISTRIBUTION = """
SELECT
    VRNA__Branch__c Branch,
    VRNA__Billing_Company__r.Name BillingCarrier,
    COUNT(Id) TotalPolicies,
    SUM(Calculated_Annualized_Premium__c) TotalAnnualizedPremium,
    SUM(VRNA__Initial_Premium_Amount__c) TotalInitialPremium,
    COUNT_DISTINCT(VRNA__Account__c) TotalCustomers
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Billing_Company__r.Name != null
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Status__c IN ('Pending Cancellation', 'Written (Sold)' , 'Renewal' , 'New', 'Cancelled', 'Non-Renewed', 'Pending', 'Rewritten', '')
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent') 
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false
    AND CreatedBy.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Billing_Company__r.Name
"""

LOB_DISTRIBUTION = """
SELECT
    VRNA__Branch__c Branch,
    VRNA__Policy_Type__c LineofBusiness,
    COUNT(Id) TotalPolicies,
    SUM(Calculated_Annualized_Premium__c) TotalAnnualizedPremium,
    SUM(VRNA__Initial_Premium_Amount__c) TotalInitialPremium,
    COUNT_DISTINCT(VRNA__Account__c) TotalCustomers
FROM VRNA__Policy__c
WHERE CCV_Policy__c = false
    AND VRNA__Branch__c != null
    AND VRNA__Policy_Type__c != null
    AND VRNA__Effective_Date__c < TODAY
    AND VRNA__Expiration_Date__c >= TODAY
    AND (VRNA__Cancellation_Date__c >= TODAY OR VRNA__Cancellation_Date__c = null)
    AND RecordType.DeveloperName LIKE 'Written%'
    AND VRNA__Package_Type__c IN ('Monoline','Package Parent')
    AND VRNA__Status__c IN ('Pending Cancellation', 'Written (Sold)' , 'Renewal' , 'New', 'Cancelled', 'Non-Renewed', 'Pending', 'Rewritten', '')
    AND VRNA__Account_Manager__r.Is_Test_User__c = false 
    AND Customer_Service_Representative__r.Is_Test_User__c = false
    AND VRNA__Primary_Producer__r.Is_Test_User__c = false 
    AND CreatedBy.Is_Test_User__c = false
GROUP BY VRNA__Branch__c, VRNA__Policy_Type__c
"""
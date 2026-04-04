# Customer Retention Rate & Retained Customers Documentation

This document outlines the logic, formulas, and SOQL queries used to calculate **Retained Customers** (also referred to as Retained Policies) and the **Customer Retention Rate** (also referred to as Policy Retention Rate) within the Agency Metrics pipeline.

## 1. Overview of Calculation Timing

The calculations behave differently depending on the current day of the month:

*   **From the 1st to the 15th of the month:** The pipeline performs a **fresh calculation** using live data.
*   **From the 16th onwards:** The pipeline **reuses the snapshot** calculated and stored in Salesforce on the 15th. 

---

## 2. Formulas (Calculated from 1st to 15th)

When performing a fresh calculation, the pipeline relies on two primary metrics:
1.  `TotalActivePoliciesLastMonthEnd`: The total number of active policies recorded at the end of the month *before* last.
2.  `LostPoliciesLastMonth`: The total number of policies lost during the *previous* month.

### Retained Customers (Retained Policies)
This represents the number of policies that remained active after accounting for the policies lost in the previous month.

**Formula:**
```text
Retained Customers = TotalActivePoliciesLastMonthEnd - LostPoliciesLastMonth
```
*(Note: The result is clipped to a minimum of 0 to avoid negative values).*

### Customer Retention Rate (Policy Retention Rate)
This represents the annualized retention percentage. It first calculates the churn rate based on the previous month's lost policies against the active policies at the start of that month, annualizes the churn, and subtracts it from 100%.

**Formula:**
```text
Annualized Churn = (LostPoliciesLastMonth / TotalActivePoliciesLastMonthEnd) * 12
Customer Retention Rate = (1 - Annualized Churn) * 100
```
*(Note: If TotalActivePoliciesLastMonthEnd is 0, the Customer Retention Rate defaults to 0%. The calculated retention rate is also clipped so it will not drop below 0%).*

---

## 3. SOQL Queries Used

The following queries extract the required data points from Salesforce.

### A. Total Active Policies Last Month End
This query retrieves the `Total_Active_Policies__c` from the `Branch_Metric__c` object for the last day of the month. The Python transformer then filters these snapshots to locate the snapshot for the end of the month *before* last.

```sql
SELECT 
    Branch_Name__c,
    Total_Active_Policies__c,
    Snapshot_Date__c
FROM Branch_Metric__c
WHERE IsLastDayOfMonth__c = true
```

### B. Lost Policies Last Month
This query counts the number of policies lost during the previous month, grouped by branch.

```sql
SELECT 
    COUNT(Id) LostPoliciesLastMonth, 
    VRNA__Branch__c Branch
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
GROUP BY VRNA__Branch__c
```

### C. Retained Customers Yesterday (Used 16th Onwards)
When the current day is the 16th or later, the pipeline does not recalculate the metrics. Instead, it queries the `Branch_Metric__c` table to retrieve the most recent snapshot (calculated on the 15th).

```sql
SELECT
    Branch_Name__c,
    Retained_Customers_Count__c,
    Customer_Retention_Rate__c
FROM Branch_Metric__c
WHERE Snapshot_Date__c = YESTERDAY
```

---

## 4. Pipeline Mapping (Salesforce Field Names)

Once the metrics are calculated or retrieved, they are mapped back to the following Salesforce fields in the `Branch_Metric__c` object before being loaded into the destination organization:

*   **`RetainedPolicies`** maps to **`Retained_Customers_Count__c`**
*   **`PolicyRetentionRate`** maps to **`Customer_Retention_Rate__c`**
total_policies_soql = '''
    SELECT
        VRNA__Branch__c,
        COUNT(Id) totalPolicies,
        COUNT_DISTINCT(VRNA__Account__c) uniqueCustomers
    FROM VRNA__Policy__c
    WHERE
        Active_Policy__c = true
        AND CCV_Policy__c = false
        AND VRNA__Branch__c != null
        AND VRNA__Account__c != null
        AND VRNA__Account__r.RecordType.DeveloperName IN ('Individual_Account_Customer', 'Business_Account_Customer')
    GROUP BY VRNA__Branch__c
    ORDER BY VRNA__Branch__c
'''
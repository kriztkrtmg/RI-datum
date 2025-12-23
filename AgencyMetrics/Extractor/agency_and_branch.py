"""
This class is used to get the agency and branch relationship from the Salesforce org.

Object name: VRNA__Policy__c
Controlling field: VRNA__Agency__c
Dependent field: VRNA__Branch__c

Since Agency and Branch have field dependency,
we need to get the agency and branch relationship from the Salesforce org.

The output should be in dictionary where key is branch and value is agency.

We've not hardcoded the relationship because we don't want to update
the code every time the relationship changes.
"""
from simple_salesforce import Salesforce
class AgencyAndBranch(object):
    def __init__(self, sf_conn):
        self.sf_conn = sf_conn
        self.BASE64_MAP = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
        self.object_name = 'VRNA__Policy__c'
        self.controlling_field_name = 'VRNA__Agency__c'
        self.dependent_field_name = 'VRNA__Branch__c'

    def get_field_describe(self, object_describe, field_name):
        for field in object_describe['fields']:
            if field['name'] == field_name:
                return field
        return None

    def get_agency_branch_mapper(self):
        agency_branch_mapping_dict = {}
        object_describe = self.sf_conn.__getattr__(self.object_name).describe()

        controlling_field_describe = self.get_field_describe(object_describe, self.controlling_field_name)
        if controlling_field_describe is None:
            return {}

        dependent_field_describe = self.get_field_describe(object_describe, self.dependent_field_name)
        if dependent_field_describe is None:
            return {}
        
        controlling_picklist_values = controlling_field_describe.get('picklistValues', [])
        dependent_picklist_values = dependent_field_describe.get('picklistValues', [])
        
        # Loop all dependent picklist values
        for dependent_picklist_value in dependent_picklist_values:
            if not dependent_picklist_value.get('active', False):
                continue
            valid_for = dependent_picklist_value.get('validFor')
            if not valid_for:
                continue
            base64chars = list(valid_for)

            for index in range(len(controlling_picklist_values)):
                controlling_picklist_value = controlling_picklist_values[index]
                if not controlling_picklist_value.get('active', False):
                    continue

                control_value = controlling_picklist_value.get('label')
                bit_index = index // 6
                bit_shift = 5 - (index % 6)
                if bit_index < len(base64chars):
                    base64_char = base64chars[bit_index]
                    base64_value = self.BASE64_MAP.index(base64_char) if base64_char in self.BASE64_MAP else 0
                    if (base64_value & (1 << bit_shift)) != 0:
                        if control_value not in agency_branch_mapping_dict:
                            agency_branch_mapping_dict[control_value] = []
                        agency_branch_mapping_dict[control_value].append(dependent_picklist_value.get('label'))
        return agency_branch_mapping_dict

    def get_branch_agency_mapper(self):
        agency_branch_mapping_dict = self.get_agency_branch_mapper()
        branch_agency_mapping_dict = { value: key for key, values_list in agency_branch_mapping_dict.items() for value in values_list}
        return branch_agency_mapping_dict
#Importing Modules
import os
import json
import re
import numpy as np
import pandas as pd
from util.config import SGException, logger
from util.ezlynx import process_ezlynx_config


class ChoiceSchemaGenerator(object):
    def __init__(self, func_args):
        """Basic Files for Operations - Will be used to save newly created configs
                Save the global variables for future use
        """
        self.insurance_line, self.lobs, self.csv_path, self.ezlynx_carriers, self.integer_fields, \
            self.bool_fields, self.nested_fields, self.list_fields= func_args
        self.composite_filter = dict()
        self.carrier_defaults = dict()
        self.changed_question_ids = list()
        self.product_lookup = dict()

    def split_and_unique_list(self, input_data):
        """Converts CSV Like data structures to sorted list with unique elements

        Args:
            input_data (_type_): list to split and unique

        Returns:
            list: unique list
        """
        if input_data is not np.nan and input_data:
            data = re.split('[;,]', input_data)
            data = [k.strip() for k in data]
            data = sorted(list(set(data)))
            return data

    def boolean_evaluate(self, variable):
        """This method is used to evaluate boolean values.
        Making them consistent.

        Args:
            variable (str): The value which is to be evaluated

        Returns:
            boolean | None: result of evalution
        """
        if variable in ['True', 'true', 'TRUE', '1', 1]:
            return True
        elif variable in ['False', 'false', 'FALSE', '0', 0]:
            return False
        else:
            return None

    def integer_evaluate(self, variable):
        """This method is used to evaluate integer values.
        Making them consistent.

        Args:
            variable (int): The value which is to be evaluated

        Returns:
            int: evaluated integer value
        """
        return int(float(variable))

    def list_evaluate(self, variable):
        """This method is used to evaluate list values.
        Making them consistent.

        Args:
            variable (str): The value which is to be evaluated

        Returns:
            list: evaluated list
        """
        try:
            data = eval(variable)
        except NameError:
            data = sorted(list(set(variable.split(','))))

        return data

    def object_evaluate(self, variable):
        """This method is used to evaluate dictionary values.
        Making them consistent.

        Args:
            variable (str): The value which is to be evaluated

        Returns:
            dict: evaluated object
        """
        return eval(variable)

    def evaluate_each_field_value(self, updated_field, field_value):
        """This method is used to evaluate each field value
        Args:
            updated_field (_type_): key of the field to evaluate
            field_value (_type_): value of the field to evaluate

        Returns:
            _type_: _description_
        """
        if updated_field in self.integer_fields:
            field_value = self.integer_evaluate(field_value)

        elif updated_field in self.bool_fields:
            field_value = self.boolean_evaluate(field_value)

        elif updated_field in self.nested_fields:
            field_value = self.object_evaluate(field_value)

        elif updated_field in self.list_fields and field_value is not np.nan:
            field_value = self.list_evaluate(field_value)

        return updated_field, field_value

    def clean_key_value_pair(self, my_dict):
        """Cleaning the key and value pair

        Args:
            my_dict (dict): key value pair to clean

        Returns:
            dict: cleaned dictionary
        """
        clean_dict = {}
        for key, val in my_dict.items():
            if val:
                if key in self.list_fields:
                    val = self.split_and_unique_list(val)
                    clean_dict[key] = val
                else:
                    updated_key, updated_value = self.evaluate_each_field_value(
                        key, val)
                    clean_dict[updated_key] = updated_value
        return clean_dict.copy()

    def clean_grouped_choice_data(self, json_data, grouped_data):
        """Cleans and groups the JSON data representing insurance choice documents by carrier code and choice code.

        Args:
            json_data (dict): The JSON data representing insurance choice documents.
            grouped_data (dict): A dictionary to store the cleaned and grouped data.

        Returns:
            A dictionary containing the cleaned and grouped data.
        """
        for item in json.loads(json_data):
            carriers = item.get('carriers')
            carrier_code = carriers.get('carrierCode')
            carrier_choice_code = carriers.get('carrierChoiceCode')

            if not grouped_data.get((carrier_code, carrier_choice_code)):
                grouped_data[(carrier_code, carrier_choice_code)] = {'choices': {}, 'carriers': []}

            choices = item.get('choices')
            products = item.get('products')
            carriers = item.get('carriers')
            refined_products = self.clean_key_value_pair(products)
            refined_choices = self.clean_key_value_pair(choices)
            refined_carriers = self.clean_key_value_pair(carriers)
            refined_carriers['products'] = [refined_products]

            grouped_data[(carrier_code, carrier_choice_code)]['choices'].update(refined_choices)
            grouped_data[(carrier_code, carrier_choice_code)]['carriers'].append(refined_carriers)
        return grouped_data

    def create_choice_carrier_block(self, choice_document, grouped_data):
        """Create a carrier block for a given choice document.

        This function generates a carrier block by iterating over the provided grouped data and extracting the carriers
        and their corresponding product information. It then updates the provided choice document with the extracted
        choices and adds the generated carrier block to the document.

        Args:
            choice_document: A dictionary representing the choice document.
            grouped_data: A dictionary containing grouped data.
        """
        carriers_list = []
        productCode = []
        for carriers_and_choices in list(grouped_data.values()):
            carriers = carriers_and_choices.get('carriers')
            choices = carriers_and_choices.get('choices')
            productCode.append(choices.get('productCode'))
            carrier_document = {'products': []}
            for carrier in carriers:
                for key, val in carrier.items():
                    if key == 'products':
                        carrier_document['products'].append(val[0])
                    else:
                        carrier_document[key] = val
            if 'carrierCode' in carrier_document:
                carriers_list.append(carrier_document)
            choice_document.update(choices)
        productCode = [item for sublist in productCode for item in sublist]
        choice_document["productCode"] = sorted(set(productCode))
        
        if carriers_list:
            choice_document['carriers'] = carriers_list

    def clean_and_combine_choice_documents(self, json_data):
        """This method is used to clean and combine choices documents

        Args:
            json_data (dict): qusestion to clean and combine

        Returns:
            dict: copy of cleaned and combined choice document 
        """
        grouped_data = dict()
        acord_data = False
        acord_details = None
        choice_document = {}
        for item in json.loads(json_data):
            if not acord_data:
                acord_details = item.get('acordDetails')
            carriers = item.get('carriers')
            carrier_code = carriers.get('carrierCode')
            carrier_choice_code = carriers.get('carrierChoiceCode')
            grouped_data[(carrier_code, carrier_choice_code)] = {
                'choices': {}, 'carriers': []}

        grouped_data = self.clean_grouped_choice_data(json_data, grouped_data)
        self.create_choice_carrier_block(choice_document, grouped_data)
        if acord_details:
            acord_dict = list()
            acord_name = acord_details.get('acordName')
            acord_choice_code = acord_details.get('acordChoiceCode')
            if (acord_name and acord_choice_code):
                acord_name_list = acord_name.split(',')
                for name in acord_name_list:
                    each_doc = {}
                    each_doc['acordName'] = name
                    each_doc['acordChoiceCode'] = acord_choice_code
                    acord_dict.append(each_doc.copy())
                choice_document['acordDetails'] = acord_dict
        return choice_document.copy()

    def create_choice_json(self, sliced_df):
        """creating choice dictionary

        Args:
            sliced_df (pd.Dataframe): sliced dataframe of choices documents

        Returns:
            dict: choice documents
        """
        choice_documents = list()
        group_fields = ['name', 'code']
        sliced_df.drop_duplicates(inplace=True)
        group_by = sliced_df.groupby(by=group_fields, as_index=True,
                            sort=True, group_keys=True, observed=False, dropna=True)
        group_by = (dict(list(group_by)))
        for _, val in group_by.items():
            val["productCode"] = [d.split(",") for d in val["productCode"]]
            carrier_code = val['carrierCode']
            if not carrier_code.isnull().values.any():
                combined_df = val.assign(carriers = lambda r: list(
                    r[['carrierCode', 'carrierChoiceCode']].to_dict(orient='records')))
                combined_df = combined_df.assign(products = lambda r: list(
                    r[['productCode', 'states', 'integrationType']].to_dict(orient='records')))
                combined_df = combined_df.assign(choices = lambda r: list(
                    r[['questionId', 'elementName','name', 'code', 'priority', '_id', 'selected',
                       'neglectsOther','choiceNature','productCode', 'acordPath']].to_dict(orient='records')))
                final_df = combined_df[['carriers', 'choices', 'products']]
                final_df.reset_index(inplace=True, drop=True)
                final_df.dropna(inplace=True)
                each_doc = final_df.to_json(orient='records')
                each_doc = self.clean_and_combine_choice_documents(each_doc)
                each_doc['insuranceLine'] = self.insurance_line
                choice_documents.append(each_doc.copy())
            else:
                combined_df = val.assign(choices = lambda r: list(
                    r[['questionId', 'elementName','name', 'code', 'priority', '_id', 'selected',
                       'neglectsOther','choiceNature','productCode','acordPath']].to_dict(orient='records')))
                combined_df.reset_index(inplace=True, drop=True)
                choices_block = combined_df['choices']
                common_choice_block = choices_block[0]
                common_choice_block = self.clean_key_value_pair(common_choice_block)
                common_choice_block['insuranceLine'] = self.insurance_line
                choice_documents.append(common_choice_block.copy())
        return choice_documents

    def create_choice_configuration(self, filename):
        """parent method to create choice configurations

        Args:
            filename (str): filename of choice CSV

        Raises:
            SGException: Schema Generator's Exception

        Returns:
            list: list of documents to deploy
        """
        try:
            csv_file_path = os.path.join(self.csv_path, filename + '.csv')
            df_choices = pd.read_csv(csv_file_path, dtype=str, na_filter=False)
            df_choices.replace(r" ", "", inplace=True)
            df_choices = process_ezlynx_config(df_choices, self.ezlynx_carriers)
            df_choices = df_choices[df_choices['productCode'].apply(lambda val: any(item in val.split(',') for item in self.lobs))]
            unique_question_ids = df_choices['questionId'].unique()
            choice_container = list()
            for unique_question_id in unique_question_ids:
                sliced_df = df_choices[df_choices['questionId'] == unique_question_id]
                choice_documents = self.create_choice_json(sliced_df)
                choice_container += choice_documents
        except SGException as exception:
            raise SGException(scope="create_choice_configuration") from exception
        else:
            logger.info('Choice Configuration Created')
            return choice_container

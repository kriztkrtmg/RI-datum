"""This module is used to Extract, Transform and Load data configurations to mongo database"""
import json
import os
import re
import sys
import string
import argparse
import logging
from datetime import datetime
from util.crud import CRUD
import pandas as pd
import numpy as np
from pymongo import MongoClient
from dotenv import load_dotenv
import pymongo.errors as pyE
import src.coverage as coverage
from src.default_coverages import deploy_default_coverages

#########################################################
###****------ Exception CLass Defination ---------****###
#########################################################

load_dotenv()

class SGException(Exception):
    '''Raise if anything is wrong '''

    def __init__(self, scope, *args, message="Failed with error", error=Exception):
        """This is the initialization for SGEXception Class

        Args:
            scope (str): the functional scope where the exception occured
            message (str, optional): message to show user. Defaults to "Failed with error".
            error (str, optional): _description_. Defaults to Exception.
        """
        self.message = message
        self.scope = scope
        self.error = error
        super(SGException, self).__init__(message, scope, *args)

#########################################################
###****-------- Argument configuration -----------****###
#########################################################


parser = argparse.ArgumentParser(
    description="Personal Line Question/Choices Schema Generator", usage='%(prog)s [options]',)
parser.add_argument('--lob', '-l', choices=["AUTO", "HOME"], help='This is the name of lob you want to \
	deploy for Personal Line namely HOME or AUTO (default: %(default)s)S', required=True)
parser.add_argument('--database', '-db', default="devPhoenixDB", help='This is the name of database you want to \
	deploy to (default: %(default)s)S')
parser.add_argument('--questions', '-q',
                    help='flag indicating md_questions needs to be deployed', action='store_true')
parser.add_argument(
    '--choices', '-c', help='flag indicating md_choices needs to be deployed', action='store_true')
parser.add_argument('--coverages', '-co',
                    help='flag indicating md_coverages needs to be deployed', action='store_true')
parser.add_argument('--defaultCoverages', '-dc',
                    help='flag indicating md_default_coverages needs to be deployed', action='store_true')
arguments = parser.parse_args()

# Ignore warning for chained assignment
pd.options.mode.chained_assignment = None

#########################################################
###****-------- Logger Configuration -------------****###
#########################################################

logging.basicConfig(stream=sys.stdout,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%d-%b-%y %H:%M:%S',
                    level=logging.INFO)
logger = logging.getLogger(__name__)
logger.info('Logger Setup Completed')

#########################################################
###****-------- Configuration Section ------------****###
#########################################################

script_path = os.path.dirname(os.path.realpath(__file__))
csv_path = os.path.join(script_path, 'csv')

QUESTION_SHEET_NAME = 'Questions'
CARRIER_SHEET_NAME = 'carrierSpecificFilter'
CHOICE_SHEET_NAME = 'Choices'
COVERAGE_SHEET_NAME = 'Coverages'
COVERAGE_DEFAULT_SHEET_NAME = 'defaultCoverages'
AGENCY_STANDARD_SHEET_NAME = 'AgencyStandards'


lobs = [arguments.lob]

DB = arguments.database

collection_to_update = {
    'md_questions': arguments.questions,
    'md_choices': arguments.choices,
    'md_pl_coverage': arguments.coverages,
    'md_default_coverages': arguments.defaultCoverages
}

CONNECTION_STRING = os.getenv('LOCAL_MONGO')

delta_discard_fields = ['insuranceLine']
integer_fields = ['subHeaderPriority', 'row', 'column', 'priority']
bool_fields = ['display', 'propagation', 'bindable', 'mandatory', 'validation', 'selected', 'neglectsOther',
            'generateRegexUsingParentAnswer', 'eligiblility', 'checkCarrierIneligibility', 'isArray', 'discount',
            'premiumFactor', 'mapped', 'isNCCIDrillDowns', 'isPrimaryClassCodeSpecific', 'displayGroupDisclaimer']
nested_fields = ['validationCondition', 'propagationCondition',
            'subQuestions', 'carriers', 'disclaimers']
list_fields = ['groupCodes', 'questionIds', 'states', 'excludedStates', 'products', 'parentQuestionIds',
            'excludedIndustries', 'industries', 'dependentQuestionIds']
string_fields = ['subHeaderTitle', 'subHeaderCode', '_id', 'headerId', 'questionNature', 'questionCategory', 'label',
            'tooltip', 'parentQuestionId', 'dataType', 'inputType', 'placeHolder', 'elementName', 'validationMessage',
            'defaultValue', 'parent', 'path', 'index', 'choiceType', 'choiceUrl']

collection_check_list = [k for k, val in collection_to_update.items() if val]

if not collection_check_list:
    parser.error('You need to provide atleast one of the collections to deploy')

INSURANCE_LINE = 'PERSONAL'

accident_policy_employee = ['employerLiabilityLimit', 'stopGapLiability']
aggregate_and_occurrence = ['generalLiabilityLlimits']


accident_policy_employee_split = [{
    "priority": 1,
    "name": "perAccident"
},
    {
    "priority": 2,
    "name": "perPolicy"
},
    {
    "priority": 3,
    "name": "perOccurence"
}
]


aggregate_and_occurrence_split = [{
    "priority": 1,
    "name": "generalAggregate"
},
    {
    "priority": 2,
    "name": "eachOccurrence"
}
]


###################################################################
####***-------- End of Configuration Section --------------****####
###################################################################


class QuestionSchemaGenerator(object):
    """This class is used to generate schema for questions,choices,coverage and other collections

    Args:
        object (class): built-in python object class
    """
    def __init__(self, connection):
        """Basic Files for Operations - Will be used to save newly created configs
                Save the global variables for future use
        """
        self.composite_filter = dict()
        self.carrier_defaults = dict()
        self.changed_question_ids = list()
        self.changed_choices_ids = list()
        self.changed_coverage_ids = list()
        self.product_lookup = dict()
        current_date = datetime.now()
        self.version = current_date.strftime("%Y-%m-%d")
        self.connection = connection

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
        if updated_field in integer_fields:
            field_value = self.integer_evaluate(field_value)

        elif updated_field in bool_fields:
            field_value = self.boolean_evaluate(field_value)

        elif updated_field in nested_fields:
            field_value = self.object_evaluate(field_value)

        elif updated_field in list_fields:
            if field_value is not np.nan:
                field_value = self.list_evaluate(field_value)

        return updated_field, field_value

    def split_and_unique_list(self, input_data):
        """Converts CSV Like data structures to sorted list with unique elements

        Args:
            input_data (_type_): list to split and unique

        Returns:
            list: unique list
        """
        if input_data is not np.nan and input_data:
            data = re.split(';|,', input_data)
            data = [k.strip() for k in data]
            data = sorted(list(set(data)))
            return data

    def clean_and_combine_question_documents(self, json_data):
        """This method is used to clean and combine question documents

        Args:
            json_data (dict): questions to clean and combine
        """
        final_doc = []
        document = {}

        for item in json.loads(json_data):
            rest_copy = self._clean_rest(item['rest'])
            products_copy = self._clean_products(item['products'])
            if not document:
                document.update(rest_copy)
                document['products'] = [products_copy]
            else:
                if document.items() > rest_copy.items():
                    document['products'].append(products_copy)
                    final_doc.append(document)
                else:
                    logger.debug(
                        f"scope=clean_and_combine_question_documents message=New Condition Seen: Need to handle \
                        question_id={document['questionId']}")

        return document.copy()

    def _clean_rest(self, rest):
        """
        Clean the 'rest' dictionary.

        Args:
            rest (dict): A dictionary of fields and their corresponding values.

        Returns:
            dict: A new dictionary containing only non-empty fields after
                evaluation using the 'evaluate_each_field_value' method.

        """
        rest_copy = {}
        for key, val in rest.items():
            if val:
                field, value = self.evaluate_each_field_value(key, val)
                rest_copy[field] = value
        return rest_copy

    def _clean_products(self, products):
        """Cleans the `products` dictionary.

        Args:
            products (dict): A dictionary containing product data.

        Returns:
            dict: A cleaned dictionary of product data.

        Raises:
            None

        """
        products_copy = {}
        for key, val in products.items():
            if val:
                if key in ['states', 'excludedStates', 'excludedIndustries', 'ncciCodes']:
                    val = self.split_and_unique_list(val)
                    products_copy[key] = val
                elif key == 'industryCode':
                    val = self.split_and_unique_list(val)
                    products_copy['industries'] = [{"industryCode": val}]
                else:
                    field, value = self.evaluate_each_field_value(key, val)
                    products_copy[field] = value
        return products_copy


    def process_each_questions_per_carrier(self, carrier_df, group_fields):
        """Process each question for each carrier

        Args:
            carrier_df (pd.Dataframe): Carrier Dataframe
            group_fields (list): list of fields to group by

        Returns:
            dict: a copy of the docuemnt
        """
        combined_df = carrier_df.assign(products=lambda r: list(
            r[['productCode', 'questionCode', 'states', 'excludedStates', 'excludedIndustries', 'industryCode',
            'industryGroup', 'isNCCIDrillDowns', 'isPrimaryClassCodeSpecific', 'ncciCodes','carrierQuestionCategory',
            'integrationType']].to_dict(orient='records')))
        combined_df = combined_df.reindex(columns=group_fields + ['products'])
        combined_df = combined_df.assign(
            rest=lambda r: r[['bindable', 'carrierCode', 'premiumFactor', 'mapped', 'discount']]
            .to_dict(orient='records'))
        final_df = combined_df[['rest', 'products']]
        final_df.reset_index(inplace=True, drop=True)
        final_df.dropna(inplace=True)
        each_doc = final_df.to_json(orient='records')
        each_doc = self.clean_and_combine_question_documents(each_doc)
        return each_doc.copy()

    def create_carrier_filter_json(self, sliced_df):
        """Creating carrier specific filter

        Args:
            sliced_df (pd.Dataframe): a sliced dataframe

        Returns:
            list: list of combined filters
        """
        fields_list = ['bindable', 'carrierCode', 'productCode', 'questionCode', 'carrierQuestionCategory', 'states',
                    'excludedStates', 'industryCode', 'excludedIndustries', 'ncciCodes', 'industryGroup',
                    'isNCCIDrillDowns', 'isPrimaryClassCodeSpecific', 'premiumFactor', 'mapped', 'discount',
                                        'integrationType']
        group_fields = ['bindable', 'carrierCode',
                        'premiumFactor', 'mapped', 'discount']
        refined_df = sliced_df.reindex(columns=fields_list)
        group_by = refined_df.groupby(by=group_fields, axis=0, as_index=True,
                                sort=True, group_keys=True, observed=False, dropna=True)
        group_by = (dict(list(group_by)))
        combined_filter = list()
        for _, sub_df in group_by.items():
            document = self.process_each_questions_per_carrier(
                sub_df, group_fields)
            combined_filter.append(document)

        return combined_filter

    def create_question_defaults(self, filename):
        """creating a question default

        Args:
            filename (str): file name of defaults csv

        Raises:
            SGException: Schema Generator's Exception
        """
        try:
            fields_list = ['questionId', 'carrierCode',
                           'productCode', 'defaultValue']
            csv_file_path = os.path.join(csv_path, filename + '.csv')
            dataframe = pd.read_csv(csv_file_path, dtype=str)
            dataframe.replace(r" ", "", inplace=True)
            dataframe = dataframe[~dataframe['defaultValue'].isna()]
            refined_df = dataframe.reindex(columns=fields_list)
            unique_question_ids = refined_df['questionId'].unique()
            for unique_question_id in unique_question_ids:
                sliced_df = dataframe[dataframe['questionId'] == unique_question_id]
                default_values = sliced_df['defaultValue'].unique().tolist()
                if len(default_values) > 0:
                    logger.warning(
                        f"QuestionId {unique_question_id} have defaults in carrierSpecificFilter.")
        except SGException as exception:
            raise SGException(scope="create_question_defaults") from exception
        else:
            logger.info('Question Defaults Created')

    def create_carrier_specific_filter(self, filename):
        """Create Carrier Specific Filter

        Raises:
            SGException: Schema Generator's Exception
        """
        try:
            csv_file_path = os.path.join(csv_path, filename + '.csv')
            dataframe = pd.read_csv(csv_file_path, dtype=str)
            dataframe.replace(r" ", "", inplace=True)
            unique_question_ids = dataframe['questionId'].unique()
            for unique_question_id in unique_question_ids:
                sliced_df = dataframe[dataframe['questionId'] == unique_question_id]
                # If we donot have questionCode set it to elementName
                products = sliced_df['productCode'].unique()
                self.product_lookup[unique_question_id] = products.tolist()
                carrier_filter = self.create_carrier_filter_json(sliced_df)
                self.composite_filter[unique_question_id] = carrier_filter
        except SGException as exception:
            raise SGException(scope="create_carrier_specific_filter") from exception
        else:
            logger.info('Carrier Specific Filter Created')

    def change_case(self, label):
        """Change Case

        Args:
            label (str): value to be changed

        Returns:
            str: string with case changed
        """
        label = label.lower()
        return string.capwords(label)

    def additional_question_nature_processing(self, row, question_document):
        """Do processing in question with Additonal questionNature

        Args:
            row (pandas.Series): each row of questions csv
            question_document (dict): mongo document for question
        """
        if question_document.get('questionNature') == 'ADDITIONAL':
            question_document['products'] = self.product_lookup.get(
                question_document.get('_id'))
            carriers = self.composite_filter.get(row['question-_id'])
            if carriers:
                question_document['carriers'] = carriers
            else:
                logger.warning(
                    f"Carrier Filter Not found for questionId={question_document.get('_id')} \
                        whose display={question_document.get('display')}")
        else:
            field_value = row['question-products']
            if field_value is not np.nan:
                _, field_value = self.evaluate_each_field_value(
                    'products', field_value)
                question_document['products'] = field_value

    def attributes_and_depencencies_processing(self, row, columns, question_document):
        """Process the attributes and dependencies fields in a row of a data frame and update a question document.

        Args:
            self: The object itself.
            row (pandas.core.series.Series): A row of a data frame containing question data.
            columns (list): A list of column names in the data frame.
            question_document (dict): A dictionary representing a question document to be updated.
        """
        attributes_cols = [
                k for k in columns if k.startswith('attributes-')]
        dependencies_cols = [
                k for k in columns if k.startswith('dependencies-')]
        attributes = dict()
        dependencies = dict()

        for field in attributes_cols:
            updated_field = field.split('-')[-1]
            field_value = row[field]
            if field_value is not np.nan:
                updated_field, field_value = self.evaluate_each_field_value(
                    updated_field, field_value)
                attributes[updated_field] = field_value
        if attributes:
            question_document['attributes'] = attributes

        for field in dependencies_cols:
            updated_field = field.split('-')[-1]
            field_value = row[field]
            if field_value is not np.nan:
                updated_field, field_value = self.evaluate_each_field_value(
                    updated_field, field_value)
                dependencies[updated_field] = field_value
        if dependencies:
            question_document['dependencies'] = [dependencies]

    def priority_and_dynamic_question_processing(self, row, columns, question_document):
        """Process the priority and dynamic question fields in a row of a data frame and update a question document.

        Args:
            self: The object itself.
            row (pandas.core.series.Series): A row of a data frame containing question data.
            columns (list): A list of column names in the data frame.
            question_document (dict): A dictionary representing a question document to be updated.
        """
        dynamic_cols = [k for k in columns if k.startswith('dynamic-')]
        # Handle the priority for phoenix
        header_priority = question_document.get('headerPriority')
        sub_header_priority = question_document.get('subHeaderPriority')
        priority = question_document.get('priority')
        updated_priority = str(
            header_priority) + str(sub_header_priority).zfill(3) + str(priority).zfill(3)
        question_document['priority'] = int(updated_priority)

        # Dynamic Fields
        for dynamic_col in dynamic_cols:
            if row[dynamic_col] and (row[dynamic_col] is not np.nan):
                updated_field = dynamic_col.split('-')[-1]
                field_value = row[dynamic_col]
                updated_field, field_value = self.evaluate_each_field_value(
                    updated_field, field_value)
                question_document[updated_field] = field_value

        if question_document.get('parentQuestionIds') and len(question_document.get('parentQuestionIds')) == 1:
            question_document['parentQuestionId'] = question_document.get(
                'parentQuestionIds')[0]

    def default_and_parent_question_processing(self, row, columns, question_document):
        """Process the default and parent question fields in a row of a data frame and update a question document.

        Args:
            self: The object itself.
            row (pandas.core.series.Series): A row of a data frame containing question data.
            columns (list): A list of column names in the data frame.
            question_document (dict): A dictionary representing a question document to be updated.
        """
        question_cols = [k for k in columns if k.startswith('question-') and k != 'question-carriers']
        for field in question_cols:
            if pd.notna(row[field]):
                updated_field = field.split('-')[-1]
                field_value = row[field]
                if updated_field == 'parentQuestionId':
                    updated_field = 'parentQuestionIds'
                    updated_field, field_value = self.evaluate_each_field_value(
                        updated_field, field_value)
                else:
                    updated_field, field_value = self.evaluate_each_field_value(
                        updated_field, field_value)
                if updated_field == 'defaultValue':
                    question_document['defaults'] = {'defaultValue': field_value}
                elif updated_field != 'defaultValue':
                    question_document[updated_field] = field_value

    def miscellaneous_question_processing(self, question_document):
        """Process miscellaneous questions and update the provided question document.

        Args:
        question_document (dict): A dictionary containing the question document.
        """
        if self.carrier_defaults.get(question_document.get('_id')):
            question_document['defaults'] = self.carrier_defaults.get(
                question_document.get('_id'))

        if not question_document.get('index') and question_document.get('isArray'):
            question_document['index'] = '0.0'
        else:
            question_document['index'] = '0'

        # Updated Label
            if question_document.get('headerId') == 'SAGE_UNDERWRITING_QUESTIONS_CL':
                updated_label = self.change_case(
                    question_document.get('label'))
                if updated_label:
                    question_document['label'] = updated_label

            # Delete some fields for current flow
            remove_fields = ['questionCategory']
            for field in remove_fields:
                question_document.pop(field, None)

    def create_question_configuration(self, filename):
        """Create Question Configuration

        Args:
            filename (str): CSV file name for questions
        """
        try:
            csv_file_path = os.path.join(csv_path, filename + '.csv')
            df_questions = pd.read_csv(csv_file_path, dtype=str)
            df_questions.replace(r" ", "", inplace=True)
            columns = df_questions.columns
            # Create a list based on which processing of nested configs will be easier
            question_container = list()

            df_questions = df_questions[df_questions['question-products'].isin(lobs)]
            for _, row in df_questions.iterrows():
                question_document = {
                    'insuranceLine': INSURANCE_LINE,
                    'status': 'CREATED',
                    'questionVersion': self.version,
                }
                self.default_and_parent_question_processing(row, columns, question_document)
                self.priority_and_dynamic_question_processing(row, columns, question_document)
                self.additional_question_nature_processing(row, question_document)
                self.attributes_and_depencencies_processing(row, columns, question_document)
                self.miscellaneous_question_processing(question_document)
                question_container.append(question_document.copy())
        except SGException as exception:
            raise SGException(scope="create_question_configuration") from exception
        else:
            logger.info('Question Configuration Created')
            return question_container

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
                if key in list_fields:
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

        for item in json.loads(json_data):
            if not acord_data:
                acord_details = item.get('acordDetails')
            carriers = item.get('carriers')
            carrier_code = carriers.get('carrierCode')
            carrier_choice_code = carriers.get('carrierChoiceCode')
            grouped_data[(carrier_code, carrier_choice_code)] = {
                'choices': {}, 'carriers': []}

        grouped_data = self.clean_grouped_choice_data(json_data, grouped_data)
        carriers_list = []
        choice_document = {}
        for carriers_and_choices in list(grouped_data.values()):
            carriers = carriers_and_choices.get('carriers')
            carrier_document = {'products': []}
            for carrier in carriers:
                for key, val in carrier.items():
                    if key == 'products':
                        carrier_document['products'].append(val[0])
                    else:
                        carrier_document[key] = val
            carriers_list.append(carrier_document)
            choice_document.update(carriers_and_choices.get('choices'))

        choice_document['carriers'] = carriers_list
        choice_document['insuranceLine'] = INSURANCE_LINE
        choice_document['choiceVersion'] = self.version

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
        group_by = sliced_df.groupby(by=group_fields, axis=0, as_index=True,
                            sort=True, group_keys=True, observed=False, dropna=True)
        group_by = (dict(list(group_by)))
        for _, val in group_by.items():
            carrier_code = val['carrierCode']
            if not carrier_code.isnull().values.any():
                combined_df = val.assign(carriers = lambda r: list(
                    r[['carrierCode', 'carrierChoiceCode']].to_dict(orient='records')))
                combined_df = combined_df.assign(products = lambda r: list(
                    r[['productCode', 'states', 'integrationType']].to_dict(orient='records')))
                combined_df = combined_df.assign(choices = lambda r: list(
                    r[['questionId', 'elementName','name', 'code', 'priority', '_id', 'selected', 'neglectsOther']]
                    .to_dict(orient='records')))
                final_df = combined_df[['carriers', 'choices', 'products']]
                final_df.reset_index(inplace=True, drop=True)
                final_df.dropna(inplace=True)
                each_doc = final_df.to_json(orient='records')
                each_doc = self.clean_and_combine_choice_documents(each_doc)
                choice_documents.append(each_doc.copy())
            else:
                combined_df = val.assign(choices = lambda r: list(
                    r[['questionId', 'elementName','name', 'code', 'priority', '_id', 'selected', 'neglectsOther']]
                    .to_dict(orient='records')))
                combined_df.reset_index(inplace=True, drop=True)
                choices_block = combined_df['choices']
                common_choice_block = choices_block[0]
                common_choice_block = self.clean_key_value_pair(common_choice_block)
                choice_documents.append(common_choice_block.copy())
        return choice_documents

    def create_choice_configuration(self, filename):
        """parent method to create choice configurations

        Args:
            filename (str): filename of choice CSV

        Raises:
            SGException: Schema Generator's Exception

        Returns:
            list: list of docuemnts to deploy
        """
        try:
            csv_file_path = os.path.join(csv_path, filename + '.csv')
            df_choices = pd.read_csv(csv_file_path, dtype=str)
            df_choices.replace(r" ", "", inplace=True)
            # df_choices = df_choices[df_choices['display'].isin([True, 'TRUE', 'True'])]
            df_choices = df_choices[df_choices['productCode'].isin(lobs)]
            df_choices = df_choices[df_choices['Verified'].isin(
                [True, 'TRUE', 'True', 'Yes', 'YES'])]
            unique_question_ids = df_choices['questionId'].unique()
            choice_container = list()
            for unique_question_id in unique_question_ids:
                # Testing of Choices
                sliced_df = df_choices[df_choices['questionId']
                                       == unique_question_id]
                choice_documents = self.create_choice_json(sliced_df)
                choice_container += choice_documents
        except SGException as exception:
            raise SGException(scope="create_choice_configuration") from exception
        else:
            logger.info('Choice Configuration Created')
            return choice_container

    def deploy_configurations(self, col_name, deploy_container):
        """perform crud operations and deploy documents to mongodb

        Args:
            col_name (str): name of the collection to deploy
            deploy_container (list): list of documents to deploy

        Raises:
            SGException: exception for Schema Generator class
        """
        try:
            logger.info(
                f"Pushing changes to Dev Environment for {col_name}")
            database = self.connection[DB]
            collection = database[col_name]
            _crud = CRUD(collection, lobs)
            insert_ids =[]
            deleted_count = 0
            to_delete, to_insert = _crud.get_diff_in_ids(deploy_container)
            if to_insert:
                insert_ids = _crud.insert_document(deploy_container, to_insert)
                deploy_container = [doc for doc in deploy_container if doc['_id'] not in insert_ids]
            if to_delete:
                deleted_count = _crud.delete_document(to_delete)
            update_count = _crud.update_document(deploy_container)
        except SGException as exception:
            raise SGException(message=f"Error during CRUD operation for {col_name}.",
                              scope="deploy_configurations") from exception
        else:
            logger.info(
                f"{update_count} documents UPDATED"
            )
            logger.info(
                f"{len(insert_ids)} documents INSERTED, Inserted Documents: {insert_ids}"
            )
            logger.info(
                f"{deleted_count} documents DELETED, Deleted Documents: {to_delete}"
            )


#########################################################
###****------- Functions outside of class --------****###
#########################################################

def check_mongo(connection_string, max_server_sel_delay):
    """This mehtod is used to check the mongo connection

    Args:
        connection_string (str): connection string of the mongodb to connect
        max_server_sel_delay (int): max seconds of delay allowed

    Returns:
        _type_: _description_
    """
    try:
        connection = MongoClient(
            connection_string, serverSelectionTimeoutMS=max_server_sel_delay)
        connection.server_info()
    except (pyE.ServerSelectionTimeoutError, pyE.OperationFailure, pyE.ConnectionFailure) as error:
        logger.exception(f'PyMongo cannot connect to any server: {error._message}')
        exit(0)
    else:
        logger.info('Mongo Server Status: Ready to acccept Deployment')
        return connection


if __name__ == '__main__':
    connect = check_mongo(CONNECTION_STRING, 1000)
    qs = QuestionSchemaGenerator(connect)
    container = []
    logger.info(
        f'Transforming Data for Deploying {collection_check_list} for {arguments.lob}')
    try:
        for collection_name in collection_check_list:
            if collection_name == 'md_questions':
                qs.create_carrier_specific_filter(filename=CARRIER_SHEET_NAME)
                qs.create_question_defaults(filename=CARRIER_SHEET_NAME)
                container = qs.create_question_configuration(
                    filename=QUESTION_SHEET_NAME)
            elif collection_name == 'md_choices':
                container = qs.create_choice_configuration(
                    filename=CHOICE_SHEET_NAME)
            elif collection_name == 'md_pl_coverage':
                container = coverage.deploy_coverage(
                    coverage_filename=COVERAGE_SHEET_NAME, ags_filename=AGENCY_STANDARD_SHEET_NAME)
            elif collection_name == 'md_default_coverages':
                container = deploy_default_coverages(
                    coverage_filename=COVERAGE_DEFAULT_SHEET_NAME)
            qs.deploy_configurations(col_name=collection_name, deploy_container=container)
    except SGException as E:
        logging.exception(f'Error={E}')
    else:
        logger.info('Deployment is completed')

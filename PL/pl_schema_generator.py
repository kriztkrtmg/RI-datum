import json
import pandas as pd
import numpy as np
import os
import re
import sys
import string
import argparse
import logging
from util.crud import CRUD
from datetime import datetime
from pymongo import MongoClient
import pymongo.errors as pyE
import src.coverage as coverage
from src.default_coverages import deploy_default_coverages

#########################################################
###****------ Exception CLass Defination ---------****###
#########################################################


class SGException(Exception):
    '''Raise if anything is wrong '''

    def __init__(self, scope, message="Failed with error", error=Exception, *args):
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
args = parser.parse_args()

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

question_sheet_name = 'Questions'
carrier_sheet_name = 'carrierSpecificFilter'
choice_sheet_name = 'Choices'
coverage_sheet_name = 'Coverages'
coverage_default_sheet_name = 'defaultCoverages'
agency_standard_sheet_name = 'AgencyStandards'


lobs = [args.lob]

DB = args.database

collection_to_update = {
    'md_questions': args.questions,
    'md_choices': args.choices,
    'md_pl_coverage': args.coverages,
    'md_default_coverages': args.defaultCoverages
}

# CONNECTION_STRING = "mongodb://rgdadmin:07frSJ47F6WOn8UV@localhost:27017"
CONNECTION_STRING = "mongodb://dataServAcc:NU,,XwLHZG2.gvK'@localhost:27017"
# CONNECTION_STRING = "mongodb://localhost:27017"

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

true = True
false = False
nan = None
insuranceLine = 'PERSONAL'
status = 'CREATED'


dynamic = True

accidentPolicyEmployee = ['employerLiabilityLimit', 'stopGapLiability']
aggregateAndOccurrence = ['generalLiabilityLlimits']


accidentPolicyEmployeeSplit = [{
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


aggregateAndOccurrenceSplit = [{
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
        self.version = current_date.strftime(f"%Y-%m-%d")
        self.connection = connection

    def booleanEvaluate(self, variable):
        if variable in ['True', 'true', 'TRUE', '1', 1]:
            return True
        elif variable in ['False', 'false', 'FALSE', '0', 0]:
            return False
        else:
            return None

    def integerEvaluate(self, variable):
        return int(float(variable))

    def listEvaluate(self, variable):
        try:
            data = eval(variable)
        except:
            data = sorted(list(set(variable.split(','))))

        return data

    def objectEvaluate(self, variable):
        return eval(variable)

    def EvaluateEachFieldValue(self, updated_field, field_value):
        """ Helps to evaluate the fields as per the data types

        """
        if updated_field in integer_fields:
            field_value = self.integerEvaluate(field_value)

        elif updated_field in bool_fields:
            field_value = self.booleanEvaluate(field_value)

        elif updated_field in nested_fields:
            field_value = self.objectEvaluate(field_value)

        elif updated_field in list_fields:
            if field_value is not np.nan:
                field_value = self.listEvaluate(field_value)

        return updated_field, field_value

    def SplitAndUniqueList(self, input_data):
        """Converts CSV Like data structures to sorted list with unique elements
        """
        if input_data is not np.nan and input_data:
            data = re.split(';|,', input_data)
            data = [k.strip() for k in data]
            data = sorted(list(set(data)))
            return data

    def CleanAndCombineQuestionDocuments(self, json_data):
        final_doc = []
        document = {}
        for item in json.loads(json_data):
            rest = item.get('rest')
            rest_copy = {}
            for key, val in rest.items():
                if val:
                    x, y = self.EvaluateEachFieldValue(key, val)
                    rest_copy[x] = y

            products = item.get('products')
            products_copy = {}
            for key, val in products.items():
                if val:
                    if key in ['states', 'excludedStates', 'excludedIndustries', 'ncciCodes']:
                        val = self.SplitAndUniqueList(val)
                        products_copy[key] = val
                    elif key == 'industryCode':
                        val = self.SplitAndUniqueList(val)
                        products_copy['industries'] = [{"industryCode": val}]
                    else:
                        x, y = self.EvaluateEachFieldValue(key, val)
                        products_copy[x] = y

            if not document:
                document.update(rest_copy)
                document['products'] = [products_copy]
            else:
                if document.items() > rest_copy.items():
                    document['products'].append(products_copy)
                    final_doc.append(document)
                else:
                    logger.debug(
                        f"scope={sys._getframe().f_code.co_name} message=New Condition Seen: Need to handle \
							question_id={document['questionId']}")

        # question_codes = [item.get('questionCode') for item in document.get('products') if item.get('questionCode')]
        # categories = [item.get('carrierQuestionCategory') for item in document.get('products')]
        # if len(set(categories)) == 1:
        # 	products = document.get('products')
        # 	for index, item in enumerate(products):
        # 		item.pop('carrierQuestionCategory', None)
        # 		products[index] = item
        # 	document['products'] = products
        # 	carrierQuestionCategory = categories[0]
        # 	if carrierQuestionCategory:
        # 		document['carrierQuestionCategory'] = carrierQuestionCategory

        # if len(set(question_codes)) == 1:
        # 	products = document.get('products')
        # 	for index, item in enumerate(products):
        # 		item.pop('questionCode', None)
        # 		products[index] = item
        # 	document['products'] = products
        # 	document['questionCode'] = question_codes[0]

        return document.copy()

    def ProcessEachQuestionsPerCarrier(self, carrier_df, group_fields):
        combined_df = carrier_df.assign(products=lambda r: list(r[['productCode', 'questionCode', 'states',
                                                                   'excludedStates', 'excludedIndustries',
                                                                   'industryCode', 'industryGroup', 'isNCCIDrillDowns',
                                                                   'isPrimaryClassCodeSpecific', 'ncciCodes',
                                                                   'carrierQuestionCategory', 'integrationType']]
                                                                .to_dict(orient='records')))
        combined_df = combined_df.reindex(columns=group_fields + ['products'])
        combined_df = combined_df.assign(rest=lambda r: r[[
                                         'bindable', 'carrierCode', 'premiumFactor', 'mapped', 'discount']]
                                         .to_dict(orient='records'))
        final_df = combined_df[['rest', 'products']]
        final_df.reset_index(inplace=True, drop=True)
        final_df.dropna(inplace=True)
        each_doc = final_df.to_json(orient='records')
        each_doc = self.CleanAndCombineQuestionDocuments(each_doc)
        return each_doc.copy()

    def CreateCarrierFilterJson(self, sliced_df):
        fields_list = ['bindable', 'carrierCode', 'productCode', 'questionCode', 'carrierQuestionCategory', 'states',
                       'excludedStates', 'industryCode', 'excludedIndustries', 'ncciCodes', 'industryGroup',
                       'isNCCIDrillDowns', 'isPrimaryClassCodeSpecific', 'premiumFactor', 'mapped', 'discount',
                                           'integrationType']
        group_fields = ['bindable', 'carrierCode',
                        'premiumFactor', 'mapped', 'discount']
        refined_df = sliced_df.reindex(columns=fields_list)
        gb = refined_df.groupby(by=group_fields, axis=0, as_index=True,
                                sort=True, group_keys=True, observed=False, dropna=True)
        gb = (dict(list(gb)))
        combined_filter = list()
        for key, sub_df in gb.items():
            document = self.ProcessEachQuestionsPerCarrier(
                sub_df, group_fields)
            combined_filter.append(document)

        return combined_filter

    def CreateQuestionDefaults(self, filename):
        try:
            fields_list = ['questionId', 'carrierCode',
                           'productCode', 'defaultValue']
            csv_file_path = os.path.join(csv_path, filename + '.csv')
            df = pd.read_csv(csv_file_path, dtype=str)
            df.replace(r" ", "", inplace=True)
            df = df[~df['defaultValue'].isna()]
            refined_df = df.reindex(columns=fields_list)
            uniqueQuestionIds = refined_df['questionId'].unique()
            for uniqueQuestionId in uniqueQuestionIds:
                sliced_df = df[df['questionId'] == uniqueQuestionId]
                products = sliced_df['productCode'].unique().tolist()
                defaultValues = sliced_df['defaultValue'].unique().tolist()
                # if len(defaultValues) == 1:
                #     self.carrier_defaults[uniqueQuestionId] = {
                #         'defaultValue': defaultValues[0], 'products': products}
                # else:
                #     logger.warning(
                #         f"Same QuestionId {uniqueQuestionId} has different defaults")
                if len(defaultValues) > 0:
                    logger.warning(
                        f"QuestionId {uniqueQuestionId} have defaults in carrierSpecificFilter.")
        except SGException:
            raise SGException(scope="CreateQuestionDefaults")
        else:
            logger.info('Question Defaults Created')

    def CreateCarrierSpecificFilter(self, filename):
        try:
            csv_file_path = os.path.join(csv_path, filename + '.csv')
            df = pd.read_csv(csv_file_path, dtype=str)
            # df.drop('rater', inplace=True, axis=1)
            df.replace(r" ", "", inplace=True)
            uniqueQuestionIds = df['questionId'].unique()
            for uniqueQuestionId in uniqueQuestionIds:
                sliced_df = df[df['questionId'] == uniqueQuestionId]
                """If we donot have questionCode set it to elementName"""
                # sliced_df.questionCode.fillna(sliced_df.elementName, inplace=True)
                products = sliced_df['productCode'].unique()
                self.product_lookup[uniqueQuestionId] = products.tolist()
                carrier_filter = self.CreateCarrierFilterJson(sliced_df)
                self.composite_filter[uniqueQuestionId] = carrier_filter
        except SGException:
            raise SGException(scope="CreateCarrierSpecificFilter")
        else:
            logger.info('Carrier Specific Filter Created')

    def ChangeCase(self, label):
        label = label.lower()
        return string.capwords(label)

    def CreateQuestionConfiguration(self, filename):
        try:
            csv_file_path = os.path.join(csv_path, filename + '.csv')
            df_questions = pd.read_csv(csv_file_path, dtype=str)
            df_questions.replace(r" ", "", inplace=True)
            columns = df_questions.columns
            """Create a list based on which processing of nested configs will be easier"""
            question_cols = [k for k in columns if k.startswith(
                'question-') and k != 'question-carriers']
            dynamic_cols = [k for k in columns if k.startswith('dynamic-')]

            attributes_cols = [
                k for k in columns if k.startswith('attributes-')]
            dependencies_cols = [
                k for k in columns if k.startswith('dependencies-')]
            question_container = list()

            df_questions = df_questions[df_questions['Final'].isin(
                ['Yes', 'YES', 'yes'])]
            df_questions = df_questions[df_questions['question-products'].isin(
                lobs)]
            for index, row in df_questions.iterrows():
                qn_label = None
                question_document = dict()
                for field in question_cols:
                    if row[field] and (row[field] is not np.nan):
                        updated_field = field.split('-')[-1]
                        field_value = row[field]

                        # if updated_field == 'carriers':
                        # 	field_value = self.composite_filter.get(row['question-_id'])
                        # 	if not field_value:
                        # 		print ("Carrier filter not found for questionId={0}".format(row['question-_id']))

                        if updated_field == 'parentQuestionId':
                            updated_field = 'parentQuestionIds'
                            updated_field, field_value = self.EvaluateEachFieldValue(
                                updated_field, field_value)

                        else:
                            updated_field, field_value = self.EvaluateEachFieldValue(
                                updated_field, field_value)
                        
                        if updated_field == 'defaultValue':
                            question_document['defaults'] = {
                                'defaultValue': field_value
                            }
                        if updated_field != 'defaultValue':
                            question_document[updated_field] = field_value
                        question_document['insuranceLine'] = insuranceLine
                        question_document['status'] = 'CREATED'
                        question_document['questionVersion'] = self.version

                """ Handle the priority for phoenix"""
                headerPriority = question_document.get('headerPriority')
                subHeaderPriority = question_document.get('subHeaderPriority')
                priority = question_document.get('priority')
                updated_priority = str(
                    headerPriority) + str(subHeaderPriority).zfill(3) + str(priority).zfill(3)
                question_document['priority'] = int(updated_priority)

                """Dynamic Fields"""
                if dynamic:
                    for dynamic_col in dynamic_cols:
                        if row[dynamic_col] and (row[dynamic_col] is not np.nan):
                            updated_field = dynamic_col.split('-')[-1]
                            field_value = row[dynamic_col]
                            updated_field, field_value = self.EvaluateEachFieldValue(
                                updated_field, field_value)
                            question_document[updated_field] = field_value

                if question_document.get('parentQuestionIds'):
                    if len(question_document.get('parentQuestionIds')) == 1:
                        question_document['parentQuestionId'] = question_document.get(
                            'parentQuestionIds')[0]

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
                        _, field_value = self.EvaluateEachFieldValue(
                            'products', field_value)
                        question_document['products'] = field_value

                if self.carrier_defaults.get(question_document.get('_id')):
                    question_document['defaults'] = self.carrier_defaults.get(
                        question_document.get('_id'))

                if not question_document.get('index'):
                    if question_document.get('isArray'):
                        question_document['index'] = '0.0'
                    else:
                        question_document['index'] = '0'

                if qn_label:
                    question_document['label'] = qn_label

                """Updated Label"""
                if question_document.get('headerId') == 'SAGE_UNDERWRITING_QUESTIONS_CL':
                    updated_label = self.ChangeCase(
                        question_document.get('label'))
                    if updated_label:
                        question_document['label'] = updated_label

                attributes = dict()
                for field in attributes_cols:
                    updated_field = field.split('-')[-1]
                    field_value = row[field]
                    if field_value is not np.nan:
                        updated_field, field_value = self.EvaluateEachFieldValue(
                            updated_field, field_value)
                        attributes[updated_field] = field_value
                if attributes:
                    question_document['attributes'] = attributes
                dependencies = dict()
                for field in dependencies_cols:
                    updated_field = field.split('-')[-1]
                    field_value = row[field]
                    if field_value is not np.nan:
                        updated_field, field_value = self.EvaluateEachFieldValue(
                            updated_field, field_value)
                        dependencies[updated_field] = field_value
                if dependencies:
                    question_document['dependencies'] = [dependencies]

                """"Delete some fields for current flow"""
                remove_fields = ['questionCategory']
                for field in remove_fields:
                    question_document.pop(field, None)

                """No Inner form inputs configs in Static - PL Side"""
                if not dynamic:
                    if question_document.get('parentQuestionId'):
                        if not question_document.get('propagationCondition'):
                            question_document.pop('parentQuestionIds')
                            question_document.pop('parentQuestionId')

                question_container.append(question_document.copy())
        except SGException:
            raise SGException(scope="CreateQuestionConfiguration")
        else:
            logger.info('Question Configuration Created')
            return question_container

    def CleanKeyValuePair(self, my_dict):
        clean_dict = {}
        for key, val in my_dict.items():
            if val:
                if key in list_fields:
                    val = self.SplitAndUniqueList(val)
                    clean_dict[key] = val
                else:
                    updated_key, updated_value = self.EvaluateEachFieldValue(
                        key, val)
                    clean_dict[updated_key] = updated_value
        return clean_dict.copy()

    def CleanAndCombineChoiceDocuments(self, json_data):
        grouped_data = dict()
        acord_data = False
        acordDetails = None

        for item in json.loads(json_data):
            if not acord_data:
                acordDetails = item.get('acordDetails')
            carriers = item.get('carriers')
            carrierCode = carriers.get('carrierCode')
            carrierChoiceCode = carriers.get('carrierChoiceCode')
            grouped_data[(carrierCode, carrierChoiceCode)] = {
                'choices': {}, 'carriers': []}

        for item in json.loads(json_data):
            carriers = item.get('carriers')
            carrierCode = carriers.get('carrierCode')
            carrierChoiceCode = carriers.get('carrierChoiceCode')

            if not grouped_data.get((carrierCode, carrierChoiceCode)):
                choices = item.get('choices')
                products = item.get('products')
                carriers = item.get('carriers')
                refined_products = self.CleanKeyValuePair(products)
                refined_choices = self.CleanKeyValuePair(choices)
                refined_carriers = self.CleanKeyValuePair(carriers)
                refined_carriers['products'] = [refined_products]
                grouped_data[(carrierCode, carrierChoiceCode)
                             ]['choices'] = refined_choices
                grouped_data[(carrierCode, carrierChoiceCode)
                             ]['carriers'] = [refined_carriers]
            else:
                choices = item.get('choices')
                products = item.get('products')
                refined_products = self.CleanKeyValuePair(products)
                refined_choices = self.CleanKeyValuePair(choices)
                refined_carriers = self.CleanKeyValuePair(carriers)
                refined_carriers['products'] = [refined_products]
                grouped_data[(carrierCode, carrierChoiceCode)
                             ]['choices'].update(refined_choices)
                grouped_data[(carrierCode, carrierChoiceCode)
                             ]['carriers'].append(refined_carriers)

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
        choice_document['insuranceLine'] = insuranceLine
        choice_document['choiceVersion'] = self.version

        if acordDetails:
            acordDict = list()
            acordName = acordDetails.get('acordName')
            acordChoiceCode = acordDetails.get('acordChoiceCode')
            if (acordName and acordChoiceCode):
                acordNameList = acordName.split(',')
                for name in acordNameList:
                    each_doc = {}
                    each_doc['acordName'] = name
                    each_doc['acordChoiceCode'] = acordChoiceCode
                    acordDict.append(each_doc.copy())
                choice_document['acordDetails'] = acordDict

        return choice_document.copy()

    def CreateChoiceJson(self, sliced_df):
        choice_documents = list()
        group_fields = ['name', 'code']
        sliced_df.drop_duplicates(inplace=True)
        gb = sliced_df.groupby(by=group_fields, axis=0, as_index=True,
                               sort=True, group_keys=True, observed=False, dropna=True)
        gb = (dict(list(gb)))
        for key, val in gb.items():
            carrierCode = val['carrierCode']
            if not carrierCode.isnull().values.any():
                combined_df = val.assign(carriers = lambda r: list(r[['carrierCode', 'carrierChoiceCode']].to_dict(orient='records')))
                combined_df = combined_df.assign(products = lambda r: list(r[['productCode', 'states', 'integrationType']].to_dict(orient='records')))
                combined_df = combined_df.assign(choices = lambda r: list(r[['questionId', 'elementName','name', 'code', 'priority', '_id', 'selected', 'neglectsOther']].to_dict(orient='records')))
                # combined_df = combined_df.assign(acordDetails = lambda r: list(r[['acordName', 'acordChoiceCode']].to_dict(orient='records')))
                final_df = combined_df[['carriers', 'choices', 'products']]
                final_df.reset_index(inplace=True, drop=True)
                final_df.dropna(inplace=True)
                each_doc = final_df.to_json(orient='records')
                each_doc = self.CleanAndCombineChoiceDocuments(each_doc)
                choice_documents.append(each_doc.copy())
            else:
                combined_df = val.assign(choices = lambda r: list(r[['questionId', 'elementName','name', 'code', 'priority', '_id', 'selected', 'neglectsOther']].to_dict(orient='records')))
                combined_df.reset_index(inplace=True, drop=True)
                choices_block = combined_df['choices']
                common_choice_block = choices_block[0]
                common_choice_block = self.CleanKeyValuePair(common_choice_block)
                choice_documents.append(common_choice_block.copy())
        return choice_documents

    def CreateChoiceConfiguration(self, filename):
        try:
            csv_file_path = os.path.join(csv_path, filename + '.csv')
            df_choices = pd.read_csv(csv_file_path, dtype=str)
            df_choices.replace(r" ", "", inplace=True)
            # df_choices = df_choices[df_choices['display'].isin([True, 'TRUE', 'True'])]
            df_choices = df_choices[df_choices['productCode'].isin(lobs)]
            df_choices = df_choices[df_choices['Verified'].isin(
                [True, 'TRUE', 'True', 'Yes', 'YES'])]
            uniqueQuestionIds = df_choices['questionId'].unique()
            choice_container = list()
            for uniqueQuestionId in uniqueQuestionIds:
                """Testing of Choices"""
                sliced_df = df_choices[df_choices['questionId']
                                       == uniqueQuestionId]
                choice_documents = self.CreateChoiceJson(sliced_df)
                choice_container += choice_documents
        except SGException:
            raise SGException(scope="CreateChoiceConfiguration")
        else:
            logger.info('Choice Configuration Created')
            return choice_container

    def CleanAndCombineCoverageDocuments(self, json_data):
        json_data = eval(json_data)
        carriers_list = []
        coverages = list()
        coverage_documents = {}
        final_doc = {'coverages': []}
        for item in json_data:
            coveragesSet = eval(item.get('coveragesSet'))
            refined_coveragesSet = self.CleanKeyValuePair(coveragesSet)
            name = refined_coveragesSet.get('coverageValueSet')
            code = refined_coveragesSet.get('coverageResponse')
            name, code = ''.join(name.split('\\')), ''.join(code.split('\\'))
            coverage_documents[(name, code)] = {
                'carriers': [], 'coverageValueSet': None, 'coverageResponse': None}

        for item in json_data:
            carriers = eval(item.get('carriers'))
            refined_carriers = self.CleanKeyValuePair(carriers)
            carriers_list.append(refined_carriers)

            coverages = eval(item.get('coverages'))
            refined_coverages = self.CleanKeyValuePair(coverages)

            coveragesSet = eval(item.get('coveragesSet'))
            refined_coveragesSet = self.CleanKeyValuePair(coveragesSet)

            name = refined_coveragesSet.get('coverageValueSet')
            code = refined_coveragesSet.get('coverageResponse')
            name, code = ''.join(name.split('\\')), ''.join(code.split('\\'))

            if coverage_documents.get((name, code)):
                coverage_documents[(name, code)]['carriers'].append(
                    refined_carriers)
                coverage_documents[(name, code)]['coverageValueSet'] = name
                coverage_documents[(name, code)]['coverageResponse'] = code

        for value in list(coverage_documents.values()):
            final_doc['coverages'].append(value)

        final_doc.update(refined_coverages)
        final_doc['_id'] = final_doc.get('coverageName')
        final_doc['insuranceLine'] = insuranceLine
        final_doc['coverageVersion'] = self.version

        if final_doc.get('coverageName') in aggregateAndOccurrence:
            final_doc['splitCoverages'] = aggregateAndOccurrenceSplit
        elif final_doc.get('coverageName') in accidentPolicyEmployee:
            final_doc['splitCoverages'] = accidentPolicyEmployeeSplit

        return final_doc

    def CreateCoverageJson(self, sliced_df):
        combined_df = sliced_df.assign(carriers=lambda r: list(
            r[['products', 'carrierId', 'excludedStates',
                'states', 'industries', 'excludedIndustries']]
            .to_dict(orient='records')))
        combined_df = combined_df.assign(coverages=lambda r: list(
            r[['coverageName', 'coverageCategory']].to_dict(orient='records')))
        combined_df = combined_df.assign(coveragesSet=lambda r: list(
            r[['coverageValueSet', 'coverageResponse']].to_dict(orient='records')))
        final_df = combined_df[['carriers', 'coverages', 'coveragesSet']]
        final_df['carriers'] = final_df['carriers'].astype(str)
        final_df['coverages'] = final_df['coverages'].astype(str)
        final_df['coveragesSet'] = final_df['coveragesSet'].astype(str)
        final_df.drop_duplicates(inplace=True)
        final_df.reset_index(inplace=True, drop=True)
        final_df.dropna(inplace=True)
        each_doc = final_df.to_json(orient='records')
        each_doc = self.CleanAndCombineCoverageDocuments(each_doc)
        return each_doc

    def CreateCoverageConfiguration(self, filename, sheet_name):
        csv_file_path = os.path.join(csv_path, filename + '.csv')
        df_coverages = pd.read_csv(csv_file_path, dtype=str)
        df_coverages.replace(r" ", "", inplace=True)
        uniquecoverageNames = df_coverages['coverageName'].unique()
        coverage_container = list()

        with open(self.defualt_coverage_file, 'r') as fh:
            default_coverages = json.load(fh)

        for uniquecoverageName in uniquecoverageNames:
            sliced_df = df_coverages[df_coverages['coverageName']
                                     == uniquecoverageName]
            coverage_documents = self.CreateCoverageJson(sliced_df)
            defaultCoverages = default_coverages.get(
                coverage_documents.get('_id'))
            if defaultCoverages:
                coverage_documents['defaultCoverages'] = defaultCoverages['defaultCoverages']

            coverage_container.append(coverage_documents)

        coverage_container = json.dumps(coverage_container, indent=4)
        with open(self.coverage_file, 'w') as fh:
            fh.write(coverage_container)

    # We might need this method in future when we include coverages in this script
    def CreateDefaultCoverages(self, filename):
        csv_file_path = os.path.join(csv_path, filename + '.csv')
        default_cov_df = pd.read_csv(csv_file_path, dtype=str)
        default_cov_df.replace(r" ", "", inplace=True)
        unique_coverage_ids = default_cov_df['elementName'].unique()
        default_coverages = dict()
        for unique_coverage_id in unique_coverage_ids:
            temp_df = default_cov_df[default_cov_df['elementName']
                                     == unique_coverage_id]
            defaultCoverages = list()
            each_doc = {}
            for index, row in temp_df.iterrows():
                products = list(set([k.strip()
                                for k in row['productCode'].split(',')]))
                coverageResponse = row['coverageResponse']
                coverageValue = row['coverageValue']
                carrierCode = row['carrierCode']
                states = sorted(
                    list(set([k.strip() for k in row['states'].split(',')])))
                document = {'products': products, 'coverageResponse': coverageResponse,
                            'coverageValue': coverageValue, 'carrierCode': carrierCode, 'states': states}
                defaultCoverages.append(document.copy())

            each_doc['defaultCoverages'] = defaultCoverages
            default_coverages[unique_coverage_id] = each_doc.copy()
        return default_coverages

    def DeployConfigurations(self, collection_name, container):
        try:
            logger.info(
                f"Pushing changes to Dev Environment for {collection_name}")
            db = self.connection[DB]
            collection = db[collection_name]
            _crud = CRUD(collection, lobs)
            deleted_ids = insert_ids =[]
            deleted_count = 0
            to_delete, to_insert = _crud.get_diff_in_ids(container)
            if to_insert:
                insert_ids = _crud.insert_document(container, to_insert)
                container = [doc for doc in container if doc['_id'] not in insert_ids]
            if to_delete:
                deleted_count = _crud.delete_document(to_delete)
            update_count = _crud.update_document(container)
        except SGException:
            raise SGException(message=f"Error during CRUD operation for {collection_name}.",
                              scope="DeployConfigurations")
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

def check_mongo(connection_string, maxServerSelDelay):
    try:
        connection = MongoClient(
            connection_string, serverSelectionTimeoutMS=maxServerSelDelay)
        connection.server_info()
    except (pyE.ServerSelectionTimeoutError, pyE.OperationFailure, pyE.ConnectionFailure) as E:
        logger.exception(f'PyMongo cannot connect to any server: {E._message}')
        exit(0)
    except Exception as e:
        logger.exception(f'PyMongo cannot connect to any server: {e}')
        exit(0)
    else:
        logger.info(f'Mongo Server Status: Ready to acccept Deployment')
        return connection


if __name__ == '__main__':
    connect = check_mongo(CONNECTION_STRING, 1000)
    qs = QuestionSchemaGenerator(connect)
    container = []
    logger.info(
        f'Transforming Data for Deploying {collection_check_list} for {args.lob}')
    try:
        for collection_name in collection_check_list:
            if collection_name == 'md_questions':
                qs.CreateCarrierSpecificFilter(filename=carrier_sheet_name)
                qs.CreateQuestionDefaults(filename=carrier_sheet_name)
                container = qs.CreateQuestionConfiguration(
                    filename=question_sheet_name)
            elif collection_name == 'md_choices':
                container = qs.CreateChoiceConfiguration(
                    filename=choice_sheet_name)
            elif collection_name == 'md_pl_coverage':
                container = coverage.deploy_coverage(
                    coverage_filename=coverage_sheet_name, ags_filename=agency_standard_sheet_name)
            elif collection_name == 'md_default_coverages':
                container = deploy_default_coverages(
                    coverage_filename=coverage_default_sheet_name)
            qs.DeployConfigurations(
                collection_name=collection_name, container=container)
    except SGException as E:
        logging.exception(f'Error={E}')
    else:
        logger.info('Deployment is completed')

import json
import pandas as pd
import numpy as np
import os
from datetime import datetime
import re
from jsondiff import diff
import string
import argparse
from pymongo import MongoClient
from pymongo import errors

#Argument configuration
parser = argparse.ArgumentParser(description="Plersonal Line Question/Choices Schema Generator", usage='%(prog)s [options]',)
parser.add_argument('--lob', '-l', default="AUTO", choices=["AUTO", "HOME"], help='This is the name of lob you want to deploy for Personal Line namely HOME or AUTO (default: %(default)s)S')
parser.add_argument('--questions', '-q', help='flag indicating md_questions needs to be deployed',action='store_true')
parser.add_argument('--choices', '-c', help='flag indicating md_choices needs to be deployed', action='store_true')
args = parser.parse_args()

pd.options.mode.chained_assignment = None


#########################################################
###****-------- Configuration Section ------------****###
#########################################################
#versioning will be maintained via git, will be removing code for file versions later on
FILE_VERSION = "1.25"
MINOR_VERSION = '.1'

# in_file = 'SAGE_MASTER_QUESTION_POOL_PERSONAL_AUTO_v' + FILE_VERSION + '.xlsx'
in_file = [f for f in os.listdir() if f.endswith('.xlsx')][0]

question_sheet_name = 'Questions'
carrier_sheet_name = 'carrierSpecificFilter'
choice_sheet_name = 'Choices'
coverage_sheet_name = 'Coverages'
coverage_default_sheet_name = 'DEFAULT COVERAGES'


lobs = [args.lob]

deploy_environment = {
	'dev': True
}

collection_to_update = {
	'md_questions': args.questions,
	'md_choices': args.choices,
	'md_product_coverages': False
}


connection_lookup = {
	'feature': 'mongodb://172.16.10.40:27017/?serverSelectionTimeoutMS=5000&connectTimeoutMS=10000',
	'dev': 'mongodb+srv://sageProdAdmin:NpHb%21Y%3Ah%2ByxE5%3Bb~@dev-4-2.muwda.mongodb.net',
	'qa': 'mongodb+srv://qaAdmin:R%21QA%402022%24@qa-4-2.muwda.mongodb.net',
	'uat': 'mongodb+srv://uatAdmin:R%21UAT%402022%24@uat-4-2.muwda.mongodb.net',
}


delta_discard_fields = ['questionVersion', 'insuranceLine', 'choiceVersion', 'coverageVersion']
integer_fields = ['subHeaderPriority', 'row', 'column', 'priority']
bool_fields = ['display', 'propagation', 'bindable', 'mandatory', 'validation','selected','neglectsOther', 'generateRegexUsingParentAnswer', 'eligiblility', 'checkCarrierIneligibility', 'isArray', 'discount', 'premiumFactor', 'mapped', 'isNCCIDrillDowns', 'isPrimaryClassCodeSpecific', 'displayGroupDisclaimer']
nested_fields = ['validationCondition', 'propagationCondition', 'subQuestions', 'carriers', 'disclaimers']
list_fields = ['groupCodes', 'questionIds', 'states', 'excludedStates', 'products', 'parentQuestionIds', 'excludedIndustries', 'industries', 'dependentQuestionIds']
string_fields = ['subHeaderTitle', 'subHeaderCode', '_id', 'headerId', 'questionNature', 'questionCategory', 'label', 'tooltip', 'parentQuestionId', 'dataType', 'inputType', 'placeHolder', 'elementName', 'validationMessage', 'defaultValue', 'parent', 'path', 'index', 'choiceType', 'choiceUrl']

collection_check_list = [k for k, val in collection_to_update.items() if val]
environment_check_list = [k for k, val in deploy_environment.items() if val]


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
	def __init__(self):
		"""Basic Files for Operations - Will be used to save newly created configs
			Save the global variables for future use
		"""
		current_date = datetime.now()
		self.date_suffix = current_date.strftime("%Y_%m_%d_%H_%M_%S")
		self.version = current_date.strftime("%Y-%m-%d") + '-' + FILE_VERSION
		self.import_file_lookup = {}
		self.question_file = 'md_questions_v' + FILE_VERSION + MINOR_VERSION + '.json'
		self.question_delta_file = 'md_questions_delta_v' + FILE_VERSION + MINOR_VERSION + '.json'
		self.import_file_lookup['md_questions'] = {'delta':self.question_delta_file, 'complete':self.question_file}
	
		self.choice_file = 'md_choices_v' + FILE_VERSION + MINOR_VERSION + '.json'
		self.choice_delta_file = 'md_choices_delta_v' + FILE_VERSION + MINOR_VERSION + '.json'
		self.import_file_lookup['md_choices'] = {'delta':self.choice_delta_file, 'complete':self.choice_file}
		

		self.coverage_file = 'md_product_coverages_v' +  FILE_VERSION + MINOR_VERSION + '.json'
		self.defualt_coverage_file = 'md_defualt_product_coverages_v' +  FILE_VERSION + MINOR_VERSION + '.json'
		self.coverage_delta_file = 'md_product_coverages_delta_v' +  FILE_VERSION + MINOR_VERSION + '.json'
		self.import_file_lookup['md_product_coverages'] = {'delta':self.coverage_delta_file, 'complete':self.coverage_file}
		
		self.composite_filter = dict()
		self.carrier_defaults = dict()
		self.changed_question_ids = list()
		self.changed_choices_ids = list()
		self.changed_coverage_ids = list()
		self.product_lookup = dict()

	def CreateJsonFile(self, json_data, filename):
		with open(filename, 'w') as fh:
			fh.write(json_data)

	def ReadJsonFile(self, filename):
		with open(filename, 'r') as fh:
			data = json.load(fh)

		return data


	def CreateBackupFilesByEnvironment(self, deploy_environment):
		"""Dynamic Filenames based on timestamp - will be used to save the backup of relevant configs
			from the environment where we want to deploy the latest config
		"""
		self.backup_file_lookup = {}
		parent_dir = os.path.dirname(os.path.realpath(__file__))
		backup_dir = os.path.join(parent_dir, 'backup')
		if not os.path.isdir(backup_dir):
			os.mkdir(backup_dir)

		environments = [k for k, v in deploy_environment.items() if v]
		for environment in environments:
			file_suffix = '_' + environment + '_backup' + '_' + self.date_suffix + '.json'
			question_file = 'backup_md_questions_' + environment
		
			if 'feature' in environment:
				self.backup_md_questions_feature = os.path.join(backup_dir, 'md_questions' + file_suffix)
				self.backup_file_lookup[(environment, 'md_questions')] = self.backup_md_questions_feature
				
				self.backup_md_choices_feature = os.path.join(backup_dir, 'md_choices' + file_suffix)
				self.backup_file_lookup[(environment, 'md_choices')] = self.backup_md_choices_feature
				
				self.backup_md_product_feature = os.path.join(backup_dir, 'md_product_coverages' + file_suffix)
				self.backup_file_lookup[(environment, 'md_product_coverages')] = self.backup_md_product_feature
				

			elif 'dev' in environment:
				self.backup_md_questions_dev = os.path.join(backup_dir, 'md_questions' + file_suffix)
				self.backup_file_lookup[(environment, 'md_questions')] = self.backup_md_questions_dev
				

				self.backup_md_choices_dev = os.path.join(backup_dir, 'md_choices' + file_suffix)
				self.backup_file_lookup[(environment, 'md_choices')] = self.backup_md_choices_dev
				
				self.backup_md_product_dev = os.path.join(backup_dir, 'md_product_coverages' + file_suffix)
				self.backup_file_lookup[(environment, 'md_product_coverages')] = self.backup_md_product_dev
				

			elif 'qa' in environment:
				self.backup_md_questions_qa = os.path.join(backup_dir, 'md_questions' + file_suffix)
				self.backup_file_lookup[(environment, 'md_questions')] = self.backup_md_questions_qa

				self.backup_md_choices_qa = os.path.join(backup_dir, 'md_choices' + file_suffix)
				self.backup_file_lookup[(environment, 'md_choices')] = self.backup_md_choices_qa

				self.backup_md_product_qa = os.path.join(backup_dir, 'md_product_coverages' + file_suffix)
				self.backup_file_lookup[(environment, 'md_product_coverages')] = self.backup_md_product_qa


			elif 'uat' in environment:
				self.backup_md_questions_uat = os.path.join(backup_dir, 'md_questions' + file_suffix)
				self.backup_file_lookup[(environment, 'md_questions')] = self.backup_md_questions_uat

				self.backup_md_choices_uat = os.path.join(backup_dir, 'md_choices' + file_suffix)
				self.backup_file_lookup[(environment, 'md_choices')] = self.backup_md_choices_uat

				self.backup_md_product_uat = os.path.join(backup_dir, 'md_product_coverages' + file_suffix)
				self.backup_file_lookup[(environment, 'md_product_coverages')] = self.backup_md_product_uat
	

	def booleanEvaluate(self, variable):
		if variable in ['True', 'true', 'TRUE', '1', 1]:
			return True
		elif variable in ['False', 'false', 'FALSE', '0', 0]:
			return False
		else:
			return None

	def integerEvaluate(self, variable):
		return int(variable)

	def listEvaluate(self, variable):
		try:
			data = eval(variable)
		except:
			data = list(set(variable.split(',')))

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
					if key in ['states', 'excludedStates', 'excludedIndustries' ,'ncciCodes']:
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
					print ("Condition Seen: Need to handle this case")

		question_codes = [item.get('questionCode') for item in document.get('products') if item.get('questionCode')]
		categories = [item.get('carrierQuestionCategory') for item in document.get('products')]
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
		carrier_document = {}
		combined_df = carrier_df.assign(products = lambda r: list(r[['productCode', 'questionCode', 'states', 'excludedStates', 'excludedIndustries','industryCode', 'industryGroup', 'isNCCIDrillDowns', 'isPrimaryClassCodeSpecific', 'ncciCodes', 'carrierQuestionCategory', 'integrationType']].to_dict(orient='records')))
		combined_df = combined_df.reindex(columns=group_fields + ['products'])
		combined_df = combined_df.assign(rest = lambda r: r[['bindable', 'carrierCode', 'premiumFactor', 'mapped', 'discount']].to_dict(orient='records'))
		final_df = combined_df[['rest', 'products']]
		final_df.reset_index(inplace=True, drop=True)
		final_df.dropna(inplace=True)
		each_doc = final_df.to_json(orient='records')
		each_doc = self.CleanAndCombineQuestionDocuments(each_doc)
		return each_doc.copy()


	def CreateCarrierFilterJson(self, sliced_df):
		fields_list = ['bindable', 'carrierCode', 'productCode', 'questionCode', 'carrierQuestionCategory', 'states', 'excludedStates', 'industryCode', 'excludedIndustries', 'ncciCodes', 'industryGroup', 'isNCCIDrillDowns', 'isPrimaryClassCodeSpecific', 'premiumFactor', 'mapped', 'discount', 'integrationType']
		group_fields = ['bindable', 'carrierCode', 'premiumFactor', 'mapped', 'discount']
		refined_df = sliced_df.reindex(columns=fields_list)
		gb = refined_df.groupby(by=group_fields, axis=0, as_index=True, sort=True, group_keys=True, observed=False, dropna=True)
		gb = (dict(list(gb)))
		combined_filter = list()
		for key, sub_df in gb.items():
			document = self.ProcessEachQuestionsPerCarrier(sub_df, group_fields)
			combined_filter.append(document)

		return combined_filter


	def CreateQuestionDefaults(self, filename=in_file, sheet_name=question_sheet_name):
		fields_list = ['questionId', 'carrierCode', 'productCode', 'defaultValue']
		df = pd.read_excel(filename, sheet_name=sheet_name, dtype=str)
		df = df[~df['defaultValue'].isna()]
		refined_df = df.reindex(columns=fields_list)
		uniqueQuestionIds = refined_df['questionId'].unique()
		for uniqueQuestionId in uniqueQuestionIds:
			sliced_df = df[df['questionId'] == uniqueQuestionId]
			products = sliced_df['productCode'].unique().tolist()
			defaultValues = sliced_df['defaultValue'].unique().tolist()
			if len(defaultValues) == 1:
				self.carrier_defaults[uniqueQuestionId] = {'defaultValue':defaultValues[0], 'products':products}
			else:
				print ("Same QuestionId {0} has different defaults".format(uniqueQuestionId))


	def CreateCarrierSpecificFilter(self, filename, sheet_name):
		df = pd.read_excel(filename, sheet_name=sheet_name, dtype=str)
		# df.drop('rater', inplace=True, axis=1)
		uniqueQuestionIds = df['questionId'].unique()
		for uniqueQuestionId in uniqueQuestionIds:
			sliced_df = df[df['questionId'] == uniqueQuestionId]
			"""If we donot have questionCode set it to elementName"""
			# sliced_df.questionCode.fillna(sliced_df.elementName, inplace=True)
			products = sliced_df['productCode'].unique()
			self.product_lookup[uniqueQuestionId] = products.tolist()
			carrier_filter = self.CreateCarrierFilterJson(sliced_df)
			self.composite_filter[uniqueQuestionId] = carrier_filter

		# with open('carrierFilter.json', 'w') as fh:
		# 	fh.write(json.dumps(self.composite_filter, indent=4))


	def ChangeCase(self, label):
		label = label.lower()
		return string.capwords(label)

	def CreateQuestionConfiguration (self, filename, sheet_name):
		df_questions = pd.read_excel(filename, sheet_name=sheet_name, dtype=str)
		columns = df_questions.columns
		"""Create a list based on which processing of nested configs will be easier"""
		header_cols = [k for k in columns if k.startswith('header-')]
		question_cols = [k for k in columns if k.startswith('question-') and k != 'question-carriers']
		dynamic_cols = [k for k in columns if k.startswith('dynamic-')]

		attributes_cols = [k for k in columns if k.startswith('attributes-')]
		explanation_cols = [k for k in columns if k.startswith('explanation-')]
		dependencies_cols = [k for k in columns if k.startswith('dependencies-')]
		question_container = list()

		df_questions = df_questions[df_questions['Final'].isin(['Yes', 'YES', 'yes'])]
		df_questions = df_questions[df_questions['question-products'].isin(lobs)]
		for index, row in df_questions.iterrows():
			questionId = row['question-_id']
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
						updated_field, field_value = self.EvaluateEachFieldValue(updated_field, field_value)
					
					else:
						updated_field, field_value = self.EvaluateEachFieldValue(updated_field, field_value)
					
					question_document[updated_field] = field_value
					question_document['insuranceLine'] = insuranceLine
					question_document['status'] = 'CREATED'
					question_document['questionVersion'] = self.version

			""" Handle the priority for phoenix"""
			headerPriority = question_document.get('headerPriority')
			subHeaderPriority = question_document.get('subHeaderPriority')
			priority = question_document.get('priority')
			updated_priority = str(headerPriority) + str(subHeaderPriority).zfill(3) + str(priority).zfill(3)
			question_document['priority'] = int(updated_priority)

			"""Dynamic Fields"""
			if dynamic:
				for dynamic_col in dynamic_cols:
					if row[dynamic_col] and (row[dynamic_col] is not np.nan):
						updated_field = dynamic_col.split('-')[-1]
						field_value = row[dynamic_col]
						updated_field, field_value = self.EvaluateEachFieldValue(updated_field, field_value)
						question_document[updated_field] = field_value

			

			if question_document.get('parentQuestionIds'):
				if len(question_document.get('parentQuestionIds')) == 1:
					question_document['parentQuestionId'] = question_document.get('parentQuestionIds')[0]

			if question_document.get('questionNature') == 'ADDITIONAL':
				question_document['products'] = self.product_lookup.get(question_document.get('_id'))
				carriers = self.composite_filter.get(row['question-_id'])
				if carriers:
					question_document['carriers'] = carriers
				else:
					print ("Carrier Filter Not found for questionId={0}".format(question_document.get('_id')))
			else:
				field_value = row['question-products']
				if field_value is not np.nan:
					products, field_value = self.EvaluateEachFieldValue('products', field_value)
					question_document['products'] = field_value

			if self.carrier_defaults.get(question_document.get('_id')):
				question_document['defaults'] = self.carrier_defaults.get(question_document.get('_id'))

			if not question_document.get('index'):
				if question_document.get('isArray'):
					question_document['index'] = '0.0'
				else:
					question_document['index'] = '0'

			if qn_label:
				question_document['label'] = qn_label

			"""Updated Label"""
			if question_document.get('headerId') == 'SAGE_UNDERWRITING_QUESTIONS_CL':
				# print (question_document.get('_id'))
				updated_label = self.ChangeCase(question_document.get('label'))
				if updated_label:
					question_document['label'] = updated_label

			attributes = dict()
			for field in attributes_cols:
				updated_field = field.split('-')[-1]
				field_value = row[field]
				if field_value is not np.nan:			
					updated_field, field_value = self.EvaluateEachFieldValue(updated_field, field_value)
					attributes[updated_field] = field_value
			if attributes:
				question_document['attributes'] = attributes
			dependencies = dict()
			for field in dependencies_cols:
				updated_field = field.split('-')[-1]
				field_value = row[field]
				if field_value is not np.nan:			
					updated_field, field_value = self.EvaluateEachFieldValue(updated_field, field_value)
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
		return question_container
		# question_container = json.dumps(question_container, indent=4)
		# with open(self.question_file, 'w') as fh:
		# 	fh.write(question_container)


	def CleanKeyValuePair(self, my_dict):
		clean_dict = {}
		for key, val in my_dict.items():
			if val:
				if key in list_fields:
					val = self.SplitAndUniqueList(val)
					clean_dict[key] = val
				else:
					updated_key, updated_value = self.EvaluateEachFieldValue(key, val)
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
			grouped_data[(carrierCode, carrierChoiceCode)] = {'choices':{}, 'carriers':[]}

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
				grouped_data[(carrierCode, carrierChoiceCode)]['choices'] = refined_choices
				grouped_data[(carrierCode, carrierChoiceCode)]['carriers'] = [refined_carriers]
			else:
				choices = item.get('choices')
				products = item.get('products')
				refined_products = self.CleanKeyValuePair(products)
				refined_choices = self.CleanKeyValuePair(choices)
				refined_carriers = self.CleanKeyValuePair(carriers)
				refined_carriers['products'] = [refined_products]
				grouped_data[(carrierCode, carrierChoiceCode)]['choices'].update(refined_choices)
				grouped_data[(carrierCode, carrierChoiceCode)]['carriers'].append(refined_carriers)

		carriers_list = []
		choice_document = {}
		for carriers_and_choices in list(grouped_data.values()):
			carriers = carriers_and_choices.get('carriers')
			carrier_document = {'products':[]}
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
		gb = sliced_df.groupby(by=group_fields, axis=0, as_index=True, sort=True, group_keys=True, observed=False, dropna=True)
		gb = (dict(list(gb)))
		for key, val in gb.items():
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
		return choice_documents


	def CreateChoiceConfiguration(self, filename, sheet_name):
		df_choices = pd.read_excel(filename, sheet_name=sheet_name, dtype=str)
		# df_choices = df_choices[df_choices['display'].isin([True, 'TRUE', 'True'])]
		df_choices = df_choices[df_choices['productCode'].isin(lobs)]
		df_choices = df_choices[df_choices['Verified'].isin([True, 'TRUE', 'True', 'Yes', 'YES'])]
		uniqueQuestionIds = df_choices['questionId'].unique()
		choice_container = list()
		for uniqueQuestionId in uniqueQuestionIds:
			"""Testing of Choices"""
			sliced_df = df_choices[df_choices['questionId'] == uniqueQuestionId]
			choice_documents = self.CreateChoiceJson(sliced_df)
			choice_container += choice_documents

		choice_container = json.dumps(choice_container, indent=4)
		with open(self.choice_file, 'w') as fh:
			fh.write(choice_container)


	def CleanAndCombineCoverageDocuments(self, json_data):
		json_data = eval(json_data)
		carriers_list = []
		coverages = list()
		coverage_documents = {}
		final_doc = {'coverages':[]}
		for item in json_data:
			coveragesSet = eval(item.get('coveragesSet'))
			refined_coveragesSet = self.CleanKeyValuePair(coveragesSet)
			name = refined_coveragesSet.get('coverageValueSet')
			code = refined_coveragesSet.get('coverageResponse')
			name, code = ''.join(name.split('\\')), ''.join(code.split('\\'))
			coverage_documents[(name, code)] = {'carriers':[], 'coverageValueSet':None, 'coverageResponse':None}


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
				coverage_documents[(name, code)]['carriers'].append(refined_carriers)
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
		combined_df = sliced_df.assign(carriers=lambda r: list(r[['products', 'carrierId','excludedStates', 'states', 'industries', 'excludedIndustries']].to_dict(orient='records')))
		combined_df = combined_df.assign(coverages = lambda r: list(r[['coverageName', 'coverageCategory']].to_dict(orient='records')))
		combined_df = combined_df.assign(coveragesSet = lambda r: list(r[['coverageValueSet', 'coverageResponse']].to_dict(orient='records')))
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
		df_coverages = pd.read_excel(filename, sheet_name=sheet_name, dtype=str)
		uniquecoverageNames = df_coverages['coverageName'].unique()
		coverage_container = list()

		with open(self.defualt_coverage_file, 'r') as fh:
			default_coverages = json.load(fh)

		for uniquecoverageName in uniquecoverageNames:
			sliced_df = df_coverages[df_coverages['coverageName'] == uniquecoverageName]
			coverage_documents = self.CreateCoverageJson(sliced_df)
			defaultCoverages = default_coverages.get(coverage_documents.get('_id'))
			if defaultCoverages:
				coverage_documents['defaultCoverages'] = defaultCoverages['defaultCoverages']

			coverage_container.append(coverage_documents)

		coverage_container = json.dumps(coverage_container, indent=4)
		with open(self.coverage_file, 'w') as fh:
			fh.write(coverage_container)

	def CreateDefaultCoverages(self, filename, sheet_name):
		default_cov_df = pd.read_excel(filename, sheet_name=sheet_name, dtype=str)
		unique_coverage_ids = default_cov_df['elementName'].unique()
		default_coverages = dict()
		for unique_coverage_id in unique_coverage_ids:
			temp_df = default_cov_df[default_cov_df['elementName'] == unique_coverage_id]
			defaultCoverages = list()
			each_doc = {}
			for index, row in temp_df.iterrows():
				products = list(set([k.strip() for k in row['productCode'].split(',')]))
				coverageResponse = row['coverageResponse']
				coverageValue = row['coverageValue']
				carrierCode = row['carrierCode']
				states = sorted(list(set([k.strip() for k in row['states'].split(',')])))
				document = {'products' : products, 'coverageResponse' : coverageResponse, 'coverageValue' : coverageValue, 'carrierCode' : carrierCode, 'states' : states}
				defaultCoverages.append(document.copy())

			each_doc['defaultCoverages'] = defaultCoverages
			default_coverages[unique_coverage_id] = each_doc.copy()


		default_coverages = json.dumps(default_coverages)
		with open(self.defualt_coverage_file, 'w') as fh:
			fh.write(default_coverages)



	def BackupCollection(self, collection_name, environment):
		host_ip = connection_lookup.get(environment)
		filename = self.backup_file_lookup.get((environment, collection_name))
		# os.system('mongoexport "{0}" --collection={1} --db=sageDB --out={2} --jsonArray'.format(host_ip, collection_name, filename))
		# os.system('mongoexport "{0}" --collection={1} --db=phoenixDB --out={2} --jsonArray'.format(host_ip, collection_name, filename))
		os.system('mongoexport "{0}" --collection={1} --db=DataDB --out={2} --jsonArray'.format(host_ip, collection_name, filename))

	def ImportCollection(self, collection_name, environment, container):
		host_ip = connection_lookup.get(environment)
		filename = self.import_file_lookup.get(collection_name).get('complete')
		db = MongoClient(host_ip)
		count = 0
		for doc in container:
			query = {'_id': doc.get('_id')}
			result = db.DataDB[collection_name].replace_one(query, doc)
			count = count + result.modified_count
		print(f'{count} documents are replaced in {collection_name}')
		# os.system('mongoimport "{0}" --db=sageDB --collection={1} --type=json --mode=upsert --file={2} --jsonArray'.format(host_ip, collection_name, filename))
		# os.system('mongoimport "{0}" --db=phoenixDB --collection={1} --type=json --mode=upsert --file={2} --jsonArray'.format(host_ip, collection_name, filename))
		# os.system('mongoimport "{0}" --db=DataDB --collection={1} --type=json --mode=upsert --file={2} --jsonArray'.format(host_ip, collection_name, filename))
		# if collection_name == 'md_choices':
			# db.DataDB[collection_name].update_many({'_id': {'$exists': True}}, container, upsert=True)
			# os.system('mongoimport "{0}" --db=ratingDB --collection={1} --type=json --mode=upsert --file={2} --jsonArray'.format(host_ip, collection_name, filename))
			# os.system('mongoimport "{0}" --db=phoenixDB --collection={1} --type=json --mode=upsert --file={2} --jsonArray'.format(host_ip, collection_name, filename))
			# os.system('mongoimport "{0}" --db=DataDB --collection={1} --type=json --mode=upsert --file={2} --jsonArray'.format(host_ip, collection_name, filename))


	def BackupConfigurations(self, environment_check_list, collection_name):
		for environment in environment_check_list:
			self.BackupCollection(collection_name, environment)

	def DeployConfigurations(self, environment_check_list, collection_name, container):
		for environment in environment_check_list:
			self.ImportCollection(collection_name, environment, container)



	def JsonDifferenceCalculator(self, master_json, db_json):
		difference = diff(master_json, db_json, marshal=True)
		return difference




	def CreateDeltaFile(self, source_file, target_file, changed_document_ids):
		with open(source_file, 'r') as fh:
			json_data = json.load(fh)
		target_delta_dict = {v.get('_id'): v for v in json_data if v.get('_id') in changed_document_ids}
		target_delta_json = json.dumps(list(target_delta_dict.values()), indent=4)
		self.CreateJsonFile(target_delta_json, target_file)


	def ComputeChoiceDeltas(self, environment_check_list, collection_name):
		for environment in environment_check_list:
			print ("Computing Choices Deltas Between Masterpool & {} Database".format(environment))
			db_choice_file = self.backup_file_lookup.get((environment, collection_name))
			db_choices = self.ReadJsonFile(db_choice_file)
			db_choice_dict = {v.get('_id'):v for v in db_choices}

			with open(self.choice_file, 'r') as fh:
				masterpool_choices = json.load(fh)

			masterpool_choices_dict = {v.get('_id'):v for v in masterpool_choices}

			deltas = list()
			for key in list(masterpool_choices_dict.keys()):
				mp_choice = masterpool_choices_dict.get(key)
				db_choice = db_choice_dict.get(key)
				for field in delta_discard_fields:
					if mp_choice:
						mp_choice.pop(field, None)
					if db_choice:
						db_choice.pop(field, None)
				### Equivalent to Set(mp_question) - Set(db_question)
				difference = self.JsonDifferenceCalculator(mp_choice, db_choice)
				if difference:
					self.changed_choices_ids.append(key)
					difference['_id'] = key
					deltas.append(difference)

			self.CreateJsonFile(json.dumps(deltas, indent=4),'md_choices_changes_only.json')
			self.CreateDeltaFile(source_file=self.choice_file, target_file=self.choice_delta_file, changed_document_ids=self.changed_choices_ids)



	def ComputeQuestionDeltas(self, environment_check_list, collection_name):
		for environment in environment_check_list:
			print ("Computing Questions Deltas Between Masterpool & {} Database".format(environment))
			db_question_file = self.backup_file_lookup.get((environment, collection_name))
			db_questions = self.ReadJsonFile(db_question_file)
			db_question_dict = {v.get('_id'):v for v in db_questions if v}

			with open(self.question_file, 'r') as fh:
				masterpool_questions = json.load(fh)

			masterpool_question_dict = {v.get('_id'):v for v in masterpool_questions}

			deltas = list()
			for key in list(masterpool_question_dict.keys()):
				mp_question = masterpool_question_dict.get(key)
				db_question = db_question_dict.get(key)
				for field in delta_discard_fields:
					if mp_question:
						mp_question.pop(field, None)
					if db_question:
						db_question.pop(field, None)
				### Equivalent to Set(mp_question) - Set(db_question)
				difference = self.JsonDifferenceCalculator(db_question, mp_question)
				if difference:
					self.changed_question_ids.append(key)
					difference['_id'] = key
					deltas.append(difference)

			self.CreateJsonFile(json.dumps(deltas, indent=4),'md_question_changes_only.json')
			self.CreateDeltaFile(source_file=self.question_file, target_file=self.question_delta_file, changed_document_ids=self.changed_question_ids)


	def ComputeCoverageDeltas(self, environment_check_list, collection_name):
		for environment in environment_check_list:
			print ("Computing Coverage Deltas Between Masterpool & {} Database".format(environment))
			db_coverage_file = self.backup_file_lookup.get((environment, collection_name))
			db_coverages = self.ReadJsonFile(db_coverage_file)
			db_coverage_dict = {v.get('_id'):v for v in db_coverages}

			with open(self.coverage_file, 'r') as fh:
				masterpool_coverages = json.load(fh)

			masterpool_coverage_dict = {v.get('_id'):v for v in masterpool_coverages}

			deltas = list()
			for key in list(masterpool_coverage_dict.keys()):
				mp_coverage = masterpool_coverage_dict.get(key)
				db_coverage = db_coverage_dict.get(key)
				for field in delta_discard_fields:
					if mp_coverage:
						mp_coverage.pop(field, None)
					if db_coverage:
						db_coverage.pop(field, None)
				### Equivalent to Set(mp_coverage) - Set(db_coverage)
				difference = self.JsonDifferenceCalculator(db_coverage, mp_coverage)
				if difference:
					self.changed_coverage_ids.append(key)
					difference['_id'] = key
					deltas.append(difference)

			self.CreateJsonFile(json.dumps(deltas, indent=4),'md_coverage_changes_only.json')
			self.CreateDeltaFile(source_file=self.coverage_file, target_file=self.coverage_delta_file, changed_document_ids=self.changed_coverage_ids)


if __name__ == '__main__':
	qs = QuestionSchemaGenerator()
	# qs.CreateBackupFilesByEnvironment(deploy_environment)

	if 'md_questions' in collection_check_list:
		qs.CreateCarrierSpecificFilter(filename=in_file, sheet_name=carrier_sheet_name)
		qs.CreateQuestionDefaults(filename=in_file, sheet_name=carrier_sheet_name)
		questions = qs.CreateQuestionConfiguration(filename=in_file, sheet_name=question_sheet_name)
		# qs.BackupConfigurations(environment_check_list, collection_name='md_questions')
		# qs.ComputeQuestionDeltas(environment_check_list, collection_name='md_questions')
		qs.DeployConfigurations(environment_check_list, collection_name='md_questions', container=questions)

	if 'md_choices' in collection_check_list:
		choices = qs.CreateChoiceConfiguration(filename=in_file, sheet_name=choice_sheet_name)
		# qs.BackupConfigurations(environment_check_list, collection_name='md_choices')
		# qs.ComputeChoiceDeltas(environment_check_list, collection_name='md_choices')
		qs.DeployConfigurations(environment_check_list, collection_name='md_choices', container=choices)

import os
import re
import json
from bson import json_util
import pandas as pd
import numpy as np

from datetime import datetime
import argparse

parser = argparse.ArgumentParser(description="Commercial Line Question/Choices Schema Generator", usage='%(prog)s [options]',)
parser.add_argument('--questions', '-q', help='flag indicating md_questions needs to be deployed',action='store_true')
parser.add_argument('--choices', '-c', help='flag indicating md_choices needs to be deployed', action='store_true')
parser.add_argument('--covergaes', '-c', help='flag indicating md_product_covergaes needs to be deployed', action='store_true')
args = parser.parse_args()



FILE_VERSION = '1.36'
MINOR_VERSION = '.2'
in_file = [f for f in os.listdir() if f.endswith('.xlsx')][0]
question_file = 'md_questions_v' + FILE_VERSION + MINOR_VERSION + '.json'
choice_file = 'md_choices_v' + FILE_VERSION + MINOR_VERSION + '.json'
coverage_file = 'md_product_coverages_v' +  FILE_VERSION + MINOR_VERSION + '.json'
current_date = datetime.now()
date_suffix = current_date.strftime("%Y_%m_%d_%H_%M_%S")
question_version = current_date.strftime("%Y-%m-%d") + '-' + FILE_VERSION
backup_question_file = 'md_questions' + '_' + date_suffix + '.json' 
backup_choice_file = 'md_choices' + '_' + date_suffix + '.json'
backup_coverage_file = 'md_product_coverages' + '_' + date_suffix + '.json'
true = True
false = False

"""Set the flag to true for the environment you want to deploy"""
deploy_environment = {
	'dev': True,
}

"""Set the flag to true for the collections you want to deploy"""
collection_to_update = {
	'md_questions': True,
	'md_choices': True,
	'md_product_coverages': True
}


ip_lookup = {
	'feature': '172.16.10.40',
	'dev': '172.16.10.243',
	'qa': '192.168.10.161',
	'uat': '192.168.26.26'
}


collection_check_list = [k for k, val in collection_to_update.items() if val]
environment_check_list = [k for k, val in deploy_environment.items() if val]


parent_dir = os.path.dirname(os.path.realpath(__file__))
backup_dir = os.path.join(parent_dir, 'backup')
if not os.path.isdir(backup_dir):
	os.mkdir(backup_dir)


if 'feature' in environment_check_list:
	file_suffix = '_' + 'feature' + '_backup' + '_' + date_suffix + '.json'
	backup_md_questions_feature = os.path.join(backup_dir, 'md_questions' + file_suffix)
	backup_md_choices_feature = os.path.join(backup_dir, 'md_choices' + file_suffix)
	backup_md_product_coverages_feature = os.path.join(backup_dir, 'md_product_coverages' + file_suffix)


if 'dev' in environment_check_list:
	file_suffix = '_' + 'dev' + '_backup' + '_' + date_suffix + '.json'
	backup_md_questions_dev = os.path.join(backup_dir, 'md_questions' + file_suffix)
	backup_md_choices_dev = os.path.join(backup_dir, 'md_choices' + file_suffix)
	backup_md_product_coverages_dev = os.path.join(backup_dir, 'md_product_coverages' + file_suffix)

if 'qa' in environment_check_list:
	file_suffix = '_' + 'qa' + '_backup' + '_' + date_suffix + '.json'
	backup_md_questions_qa = os.path.join(backup_dir, 'md_questions' + file_suffix)
	backup_md_choices_qa = os.path.join(backup_dir, 'md_choices' + file_suffix)
	backup_md_product_coverages_qa = os.path.join(backup_dir, 'md_product_coverages' + file_suffix)

if 'uat' in environment_check_list:
	file_suffix = '_' + 'uat' + '_backup' + '_' + date_suffix + '.json'
	backup_md_questions_uat = os.path.join(backup_dir, 'md_questions' + file_suffix)
	backup_md_choices_uat = os.path.join(backup_dir, 'md_choices' + file_suffix)
	backup_md_product_coverages_uat = os.path.join(backup_dir, 'md_product_coverages' + file_suffix)



"""--------------------Questions Generation Part----------------"""
if 'md_questions' in collection_check_list:
	dtypes = {	'header-priority': float,
				'header-products': list,
				'question-row': float,
				'question-column': float,
				'question-priority': float,
				# 'question-propagation': bool,
				# 'question-propagationCondition': dict,
				# 'question-mandatory': bool,
				# 'question-validation': bool,
				# 'question-eligibility': bool,
				'question-display': bool,
				'question-index': str,
				'attributes-shouldOpenFormByDefault':bool
			}

	df_questions = pd.read_excel(in_file, sheet_name='Questions', dtype=dtypes)
	df_questions = df_questions.where(pd.notnull(df_questions), None)

	columns = df_questions.columns
	header_cols = [k for k in columns if k.startswith('header-')]
	question_cols = [k for k in columns if k.startswith('question-')]
	attributes_cols = [k for k in columns if k.startswith('attributes-')]
	explanation_cols = [k for k in columns if k.startswith('explanation-')]


	header = {}
	question = {}

	integer_fields = ['subHeaderPriority', 'row', 'column', 'priority']
	bool_fields = ['display', 'propagation', 'isbindable', 'mandatory', 'validation', 'eligibility', 'isArray']

	for index, row in df_questions.iterrows():
		verified = row['Verified']
		if verified:
			if verified.lower() == 'yes':
				qn_label = None
				sage_label = row['SageQuestionLabel']
				if sage_label:
					qn_label = sage_label

				common_products = row['header-products']
				common_products = eval(common_products)
				"""Extract the questions part"""
				question_document = {}
				"""Start: Special Cases for Inner Form Input for FE Side"""
				question_document['questionVersion'] = question_version
				attributes = dict()
				for attribute_col in attributes_cols:
					field = attribute_col.split('-')[-1]
					value = row[attribute_col]
					if value:
						if field == 'questionIds':
							attributes[field] = eval(value)
						else:
							attributes[field] = value

				if attributes:
					question_document['attributes'] = attributes.copy()
				"""End: Special Cases for Inner Form Input for FE Side"""



				for question_col in question_cols:
					field = question_col.split('-')[-1]
					carrierQuestionCategory = None
					if field == 'carrierQuestionCategory':
						carrierQuestionCategory = row[question_col]

					if field == 'carriers':
						value = row[question_col]
						if not value:
							value = None
							question_document[field] = value
						else:
							# print (row['question-_id'])
							carriers_list = eval(value)
							for index, each_carrier in enumerate(carriers_list):
								if carrierQuestionCategory:
									each_carrier['carrierQuestionCategory'] = carrierQuestionCategory 
								
								product_list = each_carrier.get('products')
								for prod_index, products in enumerate(product_list):
									"""Change productCode to string"""
									productCode = products.get('productCode')
									if productCode and isinstance(productCode, list):
										modified_product_code = productCode[0]
										if modified_product_code!='WC':
											products.pop('isAllNCCIValid', None)
										products['productCode'] = modified_product_code
									
									"""Handle issues in ncci"""
									ncciCode = products.get('ncciCode')
									if not ncciCode:
										products.pop('ncciCode', None)
									else:
										products['ncciCodes'] = ncciCode
										products.pop('ncciCode')

									"""Handle Issues in states"""
									states = products.get('states')
									if not states:
										products.pop('states', None)

									excludedStates = products.get('excludedStates')
									if not excludedStates:
										products.pop('excludedStates', None)
									
									"""Handle Issues in Industries"""
									industries = products.get('industries')
									if industries:
										for i, item in enumerate(industries):
											copy = {}
											for key, val in item.items():
												if val is not None:
													copy[key] = val
											industries[i] = copy

										for idx, each_industry in enumerate(industries):
											if not each_industry.get('industryCode'):
												if not each_industry.get('states'):
													industries.pop(idx)
										
										if len(industries) == 0:
											products.pop('industries', None)
										else:
											products['industries'] = industries

									###############################
									product_list[prod_index] = products
								carriers_list[index]['products'] = product_list

							if carriers_list:
								if isinstance(carriers_list, list):
									for index, item in enumerate(carriers_list):
										copy = item.copy()
										for k, v in copy.items():
											if v == False:
												pass
											elif not v:
												item.pop(k, None)
										carriers_list[index] = item						
							question_document[field] = carriers_list

					elif field == 'groupCodes':
						value = row[question_col]
						if value:
							question_document[field] = eval(value)

					elif field == 'subQuestions':
						value = row[question_col]
						if value:
							question_document[field] = eval(value)
					else:
						value = row[question_col]
						if value!=value:
							value = None
							question_document[field] = value
						else:
							question_document[field] = value
				
				"""Handle the special cases after questions creation"""
				if qn_label:
					# print (qn_label.lower().lower().capitalize().title())
					question_document['label'] = qn_label
					print (qn_label.lower().title())


				question_document['insuranceLine'] = 'COMMERCIAL'
				if question_document.get('questionNature') == 'COMMON':
					if isinstance(common_products, list):
						question_document['products'] = common_products

				if not question_document.get('validation'):
					question_document.pop('validationCondition.Operator', None)
					question_document.pop('validationCondition.constantValue', None)
				elif question_document.get('validationCondition'):
					validationCondition = question_document.get('validationCondition')
					question_document['validationCondition'] = eval(validationCondition)
				else:
					Operator = question_document.get('validationCondition.Operator')
					constantValue = str(question_document.get('validationCondition.constantValue'))
					if Operator and constantValue:
						validationCondition = {'Operator':Operator, 'constantValue':constantValue}
						question_document['validationCondition'] = validationCondition
						question_document.pop('validationCondition.Operator', None)
						question_document.pop('validationCondition.constantValue', None)

				if question_document.get('carrierQuestionCategory'):
					question_document.pop('carrierQuestionCategory')
				
				
				if question_document.get('propagationCondition'):
					prop_condition = question_document.get('propagationCondition')
					if isinstance(prop_condition, str):
						prop_condition = eval(prop_condition)
					question_document['propagationCondition'] = prop_condition

				if question_document.get('elementName'):
					question_document['elementName'] = question_document.get('elementName').strip()

				if question_document.get('parentQuestionId'):
					parentQuestionId = question_document.get('parentQuestionId').split(',')
					if len(parentQuestionId) > 1:
						question_document['parentQuestionIds'] = parentQuestionId
						question_document.pop('parentQuestionId')
					else:
						question_document['parentQuestionIds'] = parentQuestionId
				question_document.pop('isbindable', None)
				
				question_document_copy = {}
				for key, val in question_document.items():
					if isinstance(val, bool):
						question_document_copy[key] = val
					elif (val or val==False):
						if isinstance(val, float):
							val = int(val)
						question_document_copy[key] = val
				question_document_copy['status'] = 'CREATED'
				
				disclaimers = question_document_copy.get('disclaimers')
				if disclaimers:
					question_document_copy['disclaimers'] = eval(disclaimers)
				

				for key, val in question_document_copy.items():
					if key in bool_fields:
						if val:
							if (val == 'TRUE' or val=='True' or val == True or val==1):
								question_document_copy[key] = True
							elif (val == 'FALSE' or val== 'False' or val == False or val==0):
								question_document_copy[key] = False
						else:
							question_document_copy[key] = False

				"""Additional Configs Required by Backend"""
				if not question_document_copy.get('index'):
					if question_document_copy.get('isArray'):
						question_document_copy['index'] = '0.0'
					else:
						question_document_copy['index'] = '0'
				
				question[question_document_copy.get('_id')] = question_document_copy

	question_list = [value for key, value in question.items()]
	question_json = json.dumps(question_list, indent=4)



	with open(question_file, 'w') as fh:
		fh.write(question_json)
"""--------------------End of Questions Generation Part----------------"""


"""-------------------Choices Generation Part----------------------------"""
if 'md_choices' in collection_check_list:
	choices_data_types = {
		'selected': bool,
		'priority': int,
		'name': str,
		'code': str,
		'neglectsOther':bool
		}

	df_choices = pd.read_excel(in_file, sheet_name='CL CHOICES',dtype=choices_data_types)
	df_choices = df_choices.where(pd.notnull(df_choices), None)


	temp_carrier = {}
	for index, row in df_choices.iterrows():
		each_row_document = {}
		each_row_document['_id'] = row['_id']
		
		questionId = row['questionId']
		if questionId:
			each_row_document['questionId'] = questionId
		else:
			continue

		elementName = row['elementName']
		if elementName:
			each_row_document['elementName'] = elementName
		else:
			each_row_document['elementName'] = None
		
		name = row['name']
		each_row_document['name'] = name
		
		code = row['code']	
		selected = row['selected']
		each_row_document['selected'] = selected
		
		priority = row['priority']
		each_row_document['priority'] = priority

		neglectsOther = row['neglectsOther']
		each_row_document['neglectsOther'] = neglectsOther

		
		
		states = row['states']
		if states:
			states = list(set([k.strip() for k in states.split(',')]))
			if elementName != 'businessType':
				each_row_document['states'] = states
		
		excludedStates = row['excludedStates']
		if excludedStates:
			excludedStates = list(set([k.strip() for k in excludedStates.split(',')]))
			if elementName != 'businessType':
				each_row_document['excludedStates'] = excludedStates

		neglectsOther = row['neglectsOther']
		carrierChoiceCode = row['carrierChoiceCode']
		
		isCodeAndValueEqual = row['isCodeAndValueEqual']
		productCode = row['productCode']
		carrierCode = row['carrierCode']

		
		
		if isCodeAndValueEqual:
			if isCodeAndValueEqual.lower() == 'yes':
				each_row_document['code'] = name
			elif isCodeAndValueEqual.lower() =='no':
				each_row_document['code'] = code
			else:
				each_row_document['code'] = re.sub(r'[^A-z0-9,_]+', '', code.upper())
		else:
			if isinstance(row['code'], str):
				each_row_document['code'] = re.sub(r'[^A-z0-9,_]+', '', code.upper())
			else:
				each_row_document['code'] = code

		choice_carrier_list = carrierCode.split(',')
		choice_carrier_list = [k.strip() for k in choice_carrier_list]
		
		if len(choice_carrier_list) == 1:
			product_list = productCode.split(',')
			products = []
			for productCode in product_list:
				if elementName == 'businessType':
					if states:
						products.append({'productCode': productCode, 'states':states})
					elif excludedStates:
						products.append({'productCode': productCode, 'excludedStates':excludedStates})
					else:
						products.append({'productCode': productCode})
				else:
					products.append({'productCode': productCode})
				
				each_carrier_filter = {'carrierCode': carrierCode, 'products': products}
				if (carrierChoiceCode == carrierChoiceCode) and carrierChoiceCode:
					each_carrier_filter['carrierChoiceCode'] = carrierChoiceCode
			each_row_document['carriers'] = [each_carrier_filter.copy()]	
		else:
			temp = []
			for each_carrier in choice_carrier_list:
				product_list = productCode.split(',')
				products = []
				for item in product_list:
					if elementName == 'businessType':
						if states:
							products.append({'productCode': item, 'states':states})
						elif excludedStates:
							products.append({'productCode': item, 'excludedStates':excludedStates})
						else:
							products.append({'productCode': item})
					else:
						products.append({'productCode': item})
				temp_doc = {'carrierCode': each_carrier , 'products': [{'productCode': productCode}]}
				if (carrierChoiceCode == carrierChoiceCode) and carrierChoiceCode:
					temp_doc['carrierChoiceCode'] = carrierChoiceCode

				temp.append(temp_doc.copy())
			each_row_document['carriers'] = temp.copy()

		if temp_carrier.get((questionId, name)):
			current_carrier = each_row_document.get('carriers')
			carrierFilter = (temp_carrier.get((questionId, name))).get('carriers')
			for x in current_carrier:
				match = False
				for index, y in enumerate(carrierFilter):
					if x.get('carrierCode') == y.get('carrierCode'):
						if x.get('carrierChoiceCode') == y.get('carrierChoiceCode'):
							match = True
							y['products'] = y['products'] + x['products']
							products = list(np.unique(np.array(y['products']).astype(str)))
							temp_products = []
							for item in products:
								temp_products.append(eval(item))
							y['products'] = temp_products
							carrierFilter[index] = y
				if not match:
					carrierFilter.append(x)

		else:
			temp_carrier[(questionId, name)] = each_row_document


	with open(choice_file, 'w') as fh:
		fh.write(json.dumps(list(temp_carrier.values()), indent=4, default=json_util.default))

"""-------------------End of Choices Generation Part----------------------------"""


"""-------------Coverages Generation Part---------------------------------------"""
if 'md_product_coverages' in collection_check_list:
	df_coverages = pd.read_excel(in_file, sheet_name='CL Coverages', dtype=str)
	df_coverages = df_coverages.where(pd.notnull(df_coverages), None)

	final_coverage_schema = []
	coverage_list = {}
	carrier_list_per_coverage_value = {}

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


	for index, row in df_coverages.iterrows():
		coverageCategory = row['coverageCategory']
		_id = row['coverageName']
		coverageName = row['coverageName']
		carrierId = row['carrierId']
		excludedIndustries = row['excludedIndustries']
		excludedStates = row['excludedStates']
		industries = row['industries']
		products = row['products']
		states = row['states']
		coverageValueSet = row['coverageValueSet']
		coverageResponse = row['coverageResponse']
		if coverageResponse:
			coverageResponse = coverageResponse.strip()
			coverageResponse = re.sub(r',','',coverageResponse)
		"""Split the CSV to List"""
		if products:
			products = products.split(',')
			products = [k.strip() for k in products]

		if states:
			states = states.split(',')
			states = [k.strip() for k in states]

		if excludedStates:
			excludedStates = excludedStates.split(',')
			excludedStates = [k.strip() for k in excludedStates]


		if industries:
			industries = industries.split(',')
			industries = [k.strip() for k in industries]

		if excludedIndustries:
			excludedIndustries = excludedIndustries.split(',')
			excludedIndustries = [k.strip() for k in excludedIndustries]

		if _id:
			carrier_element_doc = {'carrierId': carrierId, 'excludedIndustries': excludedIndustries, 'excludedStates': excludedStates, 'industries': industries, 'products': products, 'states': states}
			carrier_element = {key: val for key, val in carrier_element_doc.items() if val}
			if not carrier_list_per_coverage_value.get((_id, coverageValueSet)):
				carrier_list_per_coverage_value[(_id,coverageValueSet)] = {'carriers':None, 'coverageResponse':None, 'coverageValueSet':None}
				carrier_list_per_coverage_value[(_id,coverageValueSet)]['carriers'] = [carrier_element]
				carrier_list_per_coverage_value[(_id,coverageValueSet)]['coverageResponse'] = coverageResponse
				carrier_list_per_coverage_value[(_id,coverageValueSet)]['coverageValueSet'] = coverageValueSet
				carrier_list_per_coverage_value[(_id,coverageValueSet)]['coverage_category'] = coverageCategory
			else:
				carrier_list_per_coverage_value[(_id,coverageValueSet)]['carriers'].append(carrier_element)
			

	for key, val in carrier_list_per_coverage_value.items():
		coverageCategory = val.get('coverage_category')
		val.pop('coverage_category', None)
		if not coverage_list.get(key[0]):
			coverage_list[key[0]] = {'coverages': [val], 'splitCoverages':None, '_id':key[0], 'coverageName':key[0], 'coverageCategory':coverageCategory}
		else:
			coverage_list[key[0]]['coverages'].append(val)


	final_coverage_list = []
	for item in coverage_list:
		coverage_list[item]['insuranceLine'] = 'COMMERCIAL'
		if coverage_list[item].get('_id') in aggregateAndOccurrence:
			coverage_list[item]['splitCoverages'] = aggregateAndOccurrenceSplit
		elif coverage_list[item].get('_id') in accidentPolicyEmployee:
			coverage_list[item]['splitCoverages'] = accidentPolicyEmployeeSplit
		else:
			coverage_list[item].pop('splitCoverages', None)

		final_coverage_list.append(coverage_list[item])


	with open(coverage_file, 'w') as fh:
		fh.write(json.dumps(final_coverage_list, indent=4))
"""-------------End of Coverages Generation Part---------------------------------------"""


"""Backup and then Update collections in Feature"""
if 'feature' in environment_check_list:
	host_ip = ip_lookup.get('feature')
	if 'md_questions' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_questions --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_questions_feature))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_questions --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, question_file))
	
	if 'md_choices' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_choices --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_choices_feature))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_choices --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, choice_file))
	
	if 'md_product_coverages' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_product_coverages --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_product_coverages_feature))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_product_coverages --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, coverage_file))




"""Backup and then Update collections in Dev"""
if 'dev' in environment_check_list:
	host_ip = ip_lookup.get('dev')
	if 'md_questions' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_questions --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_questions_dev))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_questions --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, question_file))
	
	if 'md_choices' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_choices --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_choices_dev))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_choices --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, choice_file))
	
	if 'md_product_coverages' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_product_coverages --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_product_coverages_dev))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_product_coverages --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, coverage_file))




if 'qa' in environment_check_list:
	host_ip = ip_lookup.get('qa')
	if 'md_questions' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_questions --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_questions_qa))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_questions --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, question_file))
	
	if 'md_choices' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_choices --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_choices_qa))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_choices --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, choice_file))
	
	if 'md_product_coverages' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_product_coverages --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_product_coverages_qa))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_product_coverages --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, coverage_file))



if 'uat' in environment_check_list:
	host_ip = ip_lookup.get('uat')
	if 'md_questions' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_questions --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_questions_uat))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_questions --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, question_file))
	
	if 'md_choices' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_choices --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_choices_uat))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_choices --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, choice_file))
	
	if 'md_product_coverages' in collection_check_list:
		os.system('mongoexport --host={0} --collection=md_product_coverages --db=sageDB --out={1} --jsonArray'.format(host_ip, backup_md_product_coverages_uat))
		os.system('mongoimport --host={0} --db=sageDB --collection=md_product_coverages --type=json --mode=upsert --file={1} --jsonArray'.format(host_ip, coverage_file))

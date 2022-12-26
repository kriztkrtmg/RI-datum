import json
import time
import platform
import os
import pymongo
import time
from datetime import datetime
import argparse

parser = argparse.ArgumentParser(description="Data migration to Higher environ", usage='%(prog)s [options]',)
parser.add_argument('--source', '-s', default="dev", choices=["dev", "qa"], help='Source environment to be migrated: "dev", "qa", "uat" (default: %(default)s)S')
parser.add_argument('--destination', '-d', default="qa", choices=["qa", "uat"], help='Destination environment to be migrated: "qa", "uat" (default: %(default)s)S')
args = parser.parse_args()

current_date = datetime.now()
date_suffix = current_date.strftime("%Y_%m_%d_%H_%M_%S")
"""
Configuration Section
	1. You can specify the source & target environment for data migration
		from one of values ('dev', 'qa', 'uat')
	2. You can specify the carriers to migrate per lobs in carrier_configs
	3. You can set which collection to migrate by updating the values to True for collections specified
		in migrate_collection_config dictionary

"""
"""---------------------Config Parameters-----------------------"""
target_environment = args.source
source_environment = args.destination

os_system = platform.system()

carrier_configs = {
					# 'ASSURANCE': ['AUTO'],
					# 'BRWE': ['AUTO'],
					# 'NATIONWIDE': ['AUTO', 'HOME'],
					# 'SAFECO': ['AUTO', 'HOME'],
					# 'TRAVELERS': ['AUTO', 'HOME'],
					# 'DAIRYLAND': ['AUTO'],
					# 'ENCOMPASS': ['AUTO', 'HOME'],
					# 'STILLWATER': ['AUTO'],
					# 'FOREMOST': ['AUTO'],
					# 'KEMPER': ['AUTO'],
					# 'ELEPHANT': ['AUTO'],
					# 'UNPR2': ['HOME'],
					# 'HERITAGE': ['HOME'],
					# 'PROGRESSIVE': ['HOME'],
					# 'STILLWATER': ['HOME'],
					# 'GAINSCO': ['AUTO']
					'CLEARCOVER': ['AUTO'],
					'ENCOMPASS': ['AUTO'],
					'KEMPER': ['AUTO'],
					'SAFECO': ['AUTO'],
					'AMWINS': ['AUTO'],
					'DAIRYLAND': ['AUTO'],
					'NATIONALGENERAL': ['AUTO']
				}

direct_carriers = {
		'AMTRUST': ['WC'],
		'ATBAY': ['CYBER'],
		'CLEARCOVER': ['AUTO'],
		'CNINCO': ['WC', 'BOP'],
		'COALITION': ['CYBER'],
		'COTERIE':['GL', 'PL', 'BOP'],
		'COWBELL': ['CYBER'],
		'EMPLOYERS': ['WC'],
		'HIPPO': ['HOME'],
		'LMIC': ['WC', 'GL', 'BOP'],
		'MARKEL': ['WC', 'BOP'],
		'THIMBLE': ['GL']
}	

migrate_collection_config = {
				'cl_choice_api_configurations' : False,
				'md_acord_configurations': False,
				'md_acord_mapping': False,
				'md_appetite_guides' : False,
				'md_boolean_maps': False,
				'md_carrierInformation' : False,
				'md_carriers' : False,
				'md_choice_api_configurations': False,
				'md_choice_conditions':False,
				'md_choices' : False,
				'md_crm_filters': False,
				'md_default_coverages' : False,
				'md_ezlynx_templates': False,
				'md_headers': False,
				'md_industry_filter_applicable_carriers': False,
				'md_industry_occupation_mapping': False,
				'md_ineligibility_conditions': False,
				'md_line_of_business': True,
				'md_ncci_drilldowns' : False,
				'md_payroll_guides' : False,
				'md_pl_coverage' : False,
				'md_product_coverages' : False,
				'md_products' : False,
				'md_questions' : False,
				'rating_authorization_config': False,
				'rating_fetch_quotes_config': False,
				'rating_post_processing_config': False,
				'rating_pre_processing_config': False,
				'rating_template': False,
}


"""

	These collections are different in prod and Uats so cannot be migrated to prod

"""
donot_migrate_collections = [
								'rating_authorization_config',
								'rating_fetch_quotes_config',
								'rating_post_processing_config',
								'rating_pre_processing_config',
								'md_ezlynx_templates'
]


db_name_lookup = {

					'md_questions' : 'phoenixDB',
					'md_choices' : ['ratingDB', 'phoenixDB'],
					'md_product_coverages' : 'phoenixDB',
					'md_carrierInformation' : ['phoenixDB', 'ratingDB'],
					'md_pl_coverage' : 'phoenixDB',
					'md_carriers' : 'ambrosiaDB',
					'md_products' : 'ambrosiaDB',
					'md_ncci_drilldowns' : 'phoenixDB',
					'cl_industries' : 'ambrosiaDB',
					'md_appetite_guides' : 'ambrosiaDB',
					'md_payroll_guides' : 'ambrosiaDB',
					'md_default_coverages' : 'phoenixDB',
					'cl_choice_api_configurations' : 'phoenixDB',
					'md_choice_api_configurations': 'phoenixDB',
					'md_line_of_business':'phoenixDB',
					'md_acord_configurations': 'phoenixDB',
					'md_acord_mapping': 'phoenixDB',
					'md_ineligibility_conditions': 'phoenixDB',
					'md_choice_conditions': 'phoenixDB',
					'md_carriers_specific_defaults': 'phoenixDB',
					'md_crm_filters': 'phoenixDB',
					'md_industry_filter_applicable_carriers': 'ambrosiaDB',
					'md_ezlynx_templates': 'ratingDB',
					'md_industry_occupation_mapping': 'ratingDB',
					'md_boolean_maps': 'ratingDB',
					'md_headers': 'phoenixDB',
					'rating_authorization_config': 'ratingDB',
					'rating_fetch_quotes_config': 'ratingDB',
					'rating_post_processing_config': 'ratingDB',
					'rating_pre_process_state_config': 'ratingDB',
					'rating_pre_processing_config': 'ratingDB',
					'rating_template': 'ratingDB'
}

""""--------------------------End of Dynamic Configurations----------------------------------------------"""
direct_carriers_list = list(direct_carriers.keys())


""" Section for md_products """
carriers_list = [k for k in carrier_configs.keys()]
md_product_list = []
for carrierCode, lobCds in carrier_configs.items():
	for lobCd in lobCds:
		document_id = '{0}_{1}_{2}'.format('RENEGADE', lobCd, carrierCode)
		md_product_list.append(document_id)


""" Section for md_carrierInformation
	Note that since the endpoints and creds are different in direct carriers for
	production and uats, you cannot migrate md_carrierInformation for direct carriers
	from lower environment to prod environment.
"""

lobs_list = set()
carriers_info_ids = list()
for carrierCode, lobCds in carrier_configs.items():
	for lobCd in lobCds:
		document_id = '{0}_{1}_{2}'.format('RENEGADE', lobCd, carrierCode)
		if target_environment == 'prod':
			if carrierCode not in direct_carriers_list:
				carriers_info_ids.append(document_id)
			else:
				print ("You cannot migrate md_carrierInformation for direct carrierCode={0} to prod environment".format(carrierCode))
		else:
			carriers_info_ids.append(document_id)
		lobs_list.add(lobCd)
lobs_list = list(lobs_list)


"""
	Filters Generation for controlled data migration
	Only the relevant Carrier/Lobs will be migrated
"""

query_filter_by_collection = dict()
"""Generate the filter for md_questions"""
md_question_filter = list()
md_question_filter.append({'display':True, 'questionNature':'COMMON', 'products':{'$in':lobs_list}})
for carrierCode, lobCds in carrier_configs.items():
	for lobCd in lobCds:
		question_query_filter = {}
		question_query_filter['questionNature'] = 'ADDITIONAL'
		question_query_filter['display'] = True
		question_query_filter['carriers.carrierCode'] = carrierCode
		question_query_filter['carriers.products.productCode'] = lobCd
		md_question_filter.append(question_query_filter.copy())
query_filter_by_collection['md_questions'] = {'$or': md_question_filter}


"""Generate the filter for md_carriers"""
md_carriers_filter = {'_id':{'$in': carriers_list}}
query_filter_by_collection['md_carriers'] = md_carriers_filter


"""Generate the filter for md_products"""
md_products_filter = {'_id':{'$in':md_product_list}}
query_filter_by_collection['md_products'] = md_products_filter

"""Generate the filter for md_carrierInformation"""
md_carrierInformation_filter = {'_id':{'$in':carriers_info_ids}}
query_filter_by_collection['md_carrierInformation'] = md_carrierInformation_filter


"""Generate the filter for md_ncci_drilldowns"""
md_ncci_drilldowns_filter = list()
for carrierCode, lobCds in carrier_configs.items():
	for lobCd in lobCds:
		ncci_query_filter = {}
		ncci_query_filter['carrierCode'] = carrierCode
		ncci_query_filter['productCode'] = lobCd
		md_ncci_drilldowns_filter.append(ncci_query_filter.copy())
query_filter_by_collection['md_ncci_drilldowns'] = {'$or': md_ncci_drilldowns_filter}


"""Create the choice filter"""
md_choices_filter = list()
md_choices_filter.append({'carriers':{'$exists':False}})
for carrierCode, lobCds in carrier_configs.items():
	for lobCd in lobCds:
		choice_query_filter = {}
		choice_query_filter['carriers.carrierCode'] = carrierCode
		choice_query_filter['carriers.products.productCode'] = lobCd
		md_choices_filter.append(choice_query_filter.copy())
query_filter_by_collection['md_choices'] = {'$or': md_choices_filter}


"""Generate Filter For md_line_of_business"""
md_line_of_business_filter = {'_id':{'$in':carriers_info_ids}}
print (md_line_of_business_filter)
query_filter_by_collection['md_line_of_business_filter'] = md_line_of_business_filter
"""
	Custom Data Migration ----- Disable this when not needed
"""

# query_filter_by_collection['md_questions'] = {'insuranceLine':'PERSONAL', 'display':True}
# query_filter_by_collection['md_choices'] = {'insuranceLine':'PERSONAL'}
# query_filter_by_collection['md_carrierInformation'] = {'_id':{'$in':['RENEGADE_AUTO_PRCH', 'RENEGADE_AUTO_ENCOMPASS2', 'RENEGADE_AUTO_ENCOMPASS', 'RENEGADE_AUTO_PROGRESSIVE', 'RENEGADE_AUTO_KEMPERECO', 'RENEGADE_AUTO_GAINSCO', 'RENEGADE_AUTO_METLIFE', 'RENEGADE_AUTO_STILLWATER', 'RENEGADE_AUTO_KEMPERDELUXE', 'RENEGADE_AUTO_SOUTHERNGENERAL', 'RENEGADE_AUTO_ARROWHEAD', 'RENEGADE_AUTO_CLEARCOVER', 'RENEGADE_AUTO_KEMPERSTANDARD', 'RENEGADE_AUTO_TRAVELERS', 'RENEGADE_AUTO_BRWE', 'RENEGADE_AUTO_SAFECO', 'RENEGADE_AUTO_STATEAUTO', 'RENEGADE_AUTO_MERCURY', 'RENEGADE_AUTO_ASSURANCE', 'RENEGADE_AUTO_EMBARK', 'RENEGADE_AUTO_DAIRYLAND', 'RENEGADE_AUTO_NATIONALGENERAL', 'RENEGADE_AUTO_ALLSTATE', 'RENEGADE_AUTO_UAIC', 'RENEGADE_AUTO_AMWINS', 'RENEGADE_AUTO_NATIONWIDE', 'RENEGADE_AUTO_INSUREMAX', 'RENEGADE_AUTO_FOREMOST']}}
# query_filter_by_collection['md_pl_coverage'] = {'_id': 'biLiability'}
# query_filter_by_collection['md_choices'] = {'questionId':'SAGEPLHOME0131'}
query_filter_by_collection['md_carriers'] = {'_id':{'$in':['SKISAFE', 'AXISINCO']}}

if target_environment != 'prod':
	migrate_collection = [k for k, val in migrate_collection_config.items() if val]
else:
	potential_migrate_collection = [k for k, val in migrate_collection_config.items() if val]
	migrate_collection = [k for k, val in migrate_collection_config.items() if val and k not in donot_migrate_collections]
	blocked_collections = set(potential_migrate_collection) - set(migrate_collection)
	for blocked_collection in blocked_collections:
		print ("You cannot migrate collection={0} as config are different in prod and uat.\nPlease consider manual fixes for configuration management.".format(blocked_collection))
	print ("\n\n\n")


connectionUri = "mongodb://dataServAcc:NU,,XwLHZG2.gvK'@localhost:27017"
# connection_lookup = {
# 	'feature': 'mongodb://172.16.10.40:27017/?serverSelectionTimeoutMS=5000&connectTimeoutMS=10000',
# 	'dev': 'mongodb+srv://sageProdAdmin:NpHb%21Y%3Ah%2ByxE5%3Bb~@dev-4-2.muwda.mongodb.net',
# 	'qa': 'mongodb+srv://qaAdmin:R%21QA%402022%24@qa-4-2.muwda.mongodb.net',
# 	'uat': 'mongodb+srv://uatAdmin:R%21UAT%402022%24@uat-4-2.muwda.mongodb.net',
# 	'prod': 'mongodb+srv://prodDataAdmin:xaC3xaEC7Z&byH6y@prod-4-2.e5unt.mongodb.net'
# }

"""Create a backup directory within script directory"""
parent_dir = os.path.dirname(os.path.realpath(__file__))
backup_dir = os.path.join(parent_dir, 'backup')
if not os.path.isdir(backup_dir):
	os.mkdir(backup_dir)



target_suffix = '_' + target_environment + '_backup' + '_' + date_suffix + '.json'
target_filenames = list()
for collection in migrate_collection:
	document = {}
	document['filename'] = 'target_' +  collection + '_file'
	document['path'] = os.path.join(backup_dir, collection + target_suffix)
	document['collection'] = collection
	target_filenames.append(document.copy())


source_suffix = '_' + source_environment + '.json'
source_filenames = list()
for collection in migrate_collection:
	document = {}
	document['filename'] = 'source_' +  collection + '_file'
	document['path'] = os.path.join(backup_dir, collection + source_suffix)
	document['collection'] = collection
	source_filenames.append(document.copy())



def ExportCollection(database, collection, filename, environment):
	queryFilter = json.dumps(query_filter_by_collection.get(collection))
	if queryFilter and queryFilter!= 'null':
		if os_system == 'Windows':
			queryFilter = json.dumps(queryFilter,separators=(',', ':'))
			queryFilter = queryFilter.strip('\"')
			export_string = '''mongoexport "{0}" --db={1} --collection={2} --out={3} --query="{4}" --jsonArray'''.format(connectionUri, database, collection, filename, queryFilter)
		else:	
			export_string = '''mongoexport "{0}" --db={1} --collection={2} --out={3} --query='{4}' --jsonArray'''.format(connectionUri, database, collection, filename, queryFilter)
	else:
		export_string = '''mongoexport "{0}" --db={1} --collection={2} --out={3} --jsonArray'''.format(connectionUri, database, collection, filename)
	
	os.system(export_string)



def ImportCollection(database, collection, filename, environment):
	import_string = 'mongoimport "{0}" --db={1} --collection={2} --type=json --mode=upsert --file={3} --jsonArray'.format(connectionUri, database, collection, filename)
	os.system(import_string)


# """Exporting Data From Source Environment"""
for source in source_filenames:
	collection = source.get('collection')
	path = source.get('path')
	databases = db_name_lookup.get(collection)
	if isinstance(databases, list):
		for database in databases:
			ExportCollection(database, collection, path, source_environment)
	elif isinstance(databases, str):
		ExportCollection(databases, collection, path, source_environment)


if target_environment == 'prod':
	print ("Open Prod VPN....")
	time.sleep(15)

"""Backup Data From Target Environment"""
for target in target_filenames:
	# print ("Backup Data From {0} Environment".format(target_environment))
	collection = target.get('collection')
	path = target.get('path')
	databases = db_name_lookup.get(collection)
	if isinstance(databases, list):
		for database in databases:
			ExportCollection(database, collection, path, target_environment)
	elif isinstance(databases, str):
		ExportCollection(databases, collection, path, target_environment)


"""Import Source Data To Target Environment"""
for source in source_filenames:
	# print (database, collection, path, target_environment)
	# print ("Import data to {0} from {1} Environment".format(target_environment, source_environment))
	collection = source.get('collection')
	path = source.get('path')
	databases = db_name_lookup.get(collection)
	if isinstance(databases, list):
		for database in databases:
			print ("Importing data to database={0} collection={1} path={2} env={3}".format(database, collection, path, target_environment))
			ImportCollection(database, collection, path, target_environment)
	elif isinstance(databases, str):
		print ("Importing data to database={0} collection={1} path={2} env={3}".format(databases, collection, path, target_environment))
		ImportCollection(databases, collection, path, target_environment)



"""-------Transformation Specific to UAT Migrations-----------------------------"""
if target_environment == 'uat':
	client = pymongo.MongoClient(connectionUri)
	db = client.phoenixDB
	db.md_carrierInformation.update_many({"exportTransformationTemplate":"template-auto-itc-request-dev-test"},{"$set":{"exportTransformationTemplate":"template-auto-itc-request"}})
"""-------End of Transformation Specific to UAT Migrations-----------------------------"""

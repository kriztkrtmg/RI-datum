"""This module is used to Extract, Transform and Load data configurations to mongo database"""
import os
import argparse
import logging
from util.crud import CRUD
import pandas as pd
from pymongo import MongoClient
from dotenv import load_dotenv
import pymongo.errors as pyE
import src.coverage as coverage
from src.default_coverages import deploy_default_coverages
from util.ezlynx import get_ezlynx_carriers
from src.question import QuestionSchemaGenerator
from src.choice import ChoiceSchemaGenerator
from util.config import SGException, logger
from src.prism import PrismContainer
#########################################################
###****------ Selecting mongo instance ---------****###
#########################################################

load_dotenv()

#########################################################
###****-------- Argument configuration -----------****###
#########################################################

parser = argparse.ArgumentParser(
    description="Personal Line Question/Choices Schema Generator", usage='%(prog)s [options]',)
parser.add_argument('--lob', '-l', choices=["AUTO", "HOME"], help='This is the name of lob you \
    want to deploy for Personal Line namely HOME or AUTO (default: %(default)s)S', required=True)
parser.add_argument('--database', '-db', default="dev", choices=["dev", "qa", "uat", "prod"],
    help='This is the name of database you want to deploy to (default: %(default)s)S')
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
###****-------- Configuration Section ------------****###
#########################################################

INSURANCE_LINE = 'PERSONAL'
if arguments.lob == "HOME":
    lobs = ["FLOOD","HOME"]
else:
    lobs = [arguments.lob]

script_path = os.path.dirname(os.path.realpath(__file__))
csv_path = os.path.join(script_path, 'csv')

QUESTION_SHEET_NAME = 'Questions'
CARRIER_SHEET_NAME = 'carrierSpecificFilter'
CHOICE_SHEET_NAME = 'Choices'
COVERAGE_SHEET_NAME = 'Coverages'
COVERAGE_DEFAULT_SHEET_NAME = 'defaultCoverages'
AGENCY_STANDARD_SHEET_NAME = 'AgencyStandards'

EZLYNX_CARRIERS = get_ezlynx_carriers(lobs)

collection_to_update = {
    'md_questions': arguments.questions,
    'md_choices': arguments.choices,
    'md_pl_coverage': arguments.coverages,
    'md_default_coverages': arguments.defaultCoverages
}

if arguments.database == "prod":
    SERVICE_PHOENIX = "phoenixDB"
    CONNECTION_STRING = os.getenv('PROD_MONGO')
else:
    SERVICE_PHOENIX = arguments.database + "PhoenixDB"
    CONNECTION_STRING = os.getenv('LOCAL_MONGO')
# SERVICE_PRISM = arguments.database + "RatingDB"

integer_fields = ['subHeaderPriority', 'row', 'column', 'priority']
bool_fields = ['display', 'propagation', 'fullQuote', 'mandatory', 'validation', 'selected', 'neglectsOther',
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


###################################################################
####***-------- End of Configuration Section --------------****####
###################################################################

def deploy_configurations(connection, col_name, deploy_container, data_base):
    """perform crud operations and deploy documents to mongodb
    Args:
        col_name (str): name of the collection to deploy
        deploy_container (list): list of documents to deploy
        data_base (str): name of the database to deploy
    Raises:
        SGException: exception for Schema Generator class
    """
    try:
        logger.info(
            f"Pushing changes to {arguments.database} environment for {data_base} -> {col_name}")
        database = connection[data_base]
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
            f"{update_count} documents UPDATED")
        logger.info(
            f"{len(insert_ids)} documents INSERTED, Inserted Documents: {insert_ids}")
        logger.info(
            f"{deleted_count} documents DELETED, Deleted Documents: {to_delete}")

def check_mongo(connection_string, max_server_sel_delay):
    """This method is used to check the mongo connection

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
    container = []
    logger.info(
        f'Transforming Data for Deploying {collection_check_list} for {arguments.lob}')
    # prism_class = PrismContainer()
    try:
        for collection_name in collection_check_list:
            if collection_name == "md_questions":
                qns_args = (INSURANCE_LINE, lobs, csv_path, EZLYNX_CARRIERS,
                            integer_fields, bool_fields, nested_fields, list_fields)
                qns_class = QuestionSchemaGenerator(qns_args)
                qns_class.create_carrier_specific_filter(CARRIER_SHEET_NAME)
                qns_class.create_question_defaults(CARRIER_SHEET_NAME)
                container = qns_class.create_question_configuration(QUESTION_SHEET_NAME, AGENCY_STANDARD_SHEET_NAME)
                # prism_container = prism_class.questions(container)
                # deploy_configurations(connection = connect, col_name=collection_name,
                #     deploy_container=prism_container, data_base = SERVICE_PRISM)
            elif collection_name == "md_choices":
                choices_args = (INSURANCE_LINE, lobs, csv_path, EZLYNX_CARRIERS,
                    integer_fields, bool_fields, nested_fields, list_fields)
                choice_class = ChoiceSchemaGenerator(choices_args)
                container = choice_class.create_choice_configuration(CHOICE_SHEET_NAME)
            elif collection_name == "md_pl_coverage":
                container = coverage.deploy_coverage(
                    coverage_filename=COVERAGE_SHEET_NAME, ags_filename=AGENCY_STANDARD_SHEET_NAME,
                    ezlynx_carriers = EZLYNX_CARRIERS)
            elif collection_name == 'md_default_coverages':
                container = deploy_default_coverages(coverage_filename=COVERAGE_DEFAULT_SHEET_NAME)
            deploy_configurations(connection = connect, col_name=collection_name,
                                    deploy_container=container, data_base = SERVICE_PHOENIX)
    except SGException as E:
        logging.exception(f'Error={E}')
    else:
        logger.info('Deployment is completed')

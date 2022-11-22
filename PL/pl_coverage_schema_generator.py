#Coverage script for PERSONAL LINE - HOME/AUTO - Scripted by - Christopher Thokar
import pandas as pd
import json
import os
from datetime import datetime
from pymongo import MongoClient
pd.options.mode.chained_assignment = None  # default='warn'


###----------------------START OF MANUAL EDITS---------------------------------------------###

lob = "AUTO"
file_version = "1.26"

DEPLOY = True

connectionString = 'mongodb+srv://sageProdAdmin:NpHb%21Y%3Ah%2ByxE5%3Bb~@dev-4-2.muwda.mongodb.net'
client = MongoClient(connectionString)
db = client.phoenixDB
collection = db.md_pl_coverage

###----------------------END OF MANUAL EDITS---------------------------------------------###

ezlynx_common_states = "AL,CT,FL,GA,MD,NC,NJ,NY,OH,PA,SC,TN,TX,VA"

total_states = ['AK', 'AL', 'AR', 'AZ', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA', 'HI', 'IA', 'ID', 'IL', 'IN', 'KS', 'KY', 'LA', 'MA', 'MD', 'ME', 'MI', 'MN', 'MO',
    'MS', 'MT', 'NC', 'ND', 'NE', 'NH', 'NJ', 'NM', 'NV', 'NY', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC', 'SD', 'TN', 'TX', 'UT', 'VA', 'VT', 'WA', 'WI', 'WV', 'WY']

# file_name = "SAGE_MASTER_QUESTION_POOL_PERSONAL_"+lob+"_v"+file_version+".xlsx"
file_name = [f for f in os.listdir() if f.endswith('.xlsx')][0]
agencyStandards_df = pd.read_excel(file_name, sheet_name='AgencyStandards', dtype=str)
coverages_df = pd.read_excel(file_name, sheet_name='Coverages', dtype=str)
coverages_df['priority'] = [int(d) for d in coverages_df['priority']]

def handleStates(row):
    if row['Remarks'] == "EZLYNX_COMMON":
        return ezlynx_common_states
    elif type(row['excluded_states']) == str:
        return ",".join(sorted(set(total_states) - set(row['excluded_states'].split(","))))
    else:
        return row['states']

coverages_df['states'] = coverages_df.apply(handleStates, axis=1)
coverages_df.drop(columns=['excluded_states','Remarks','Additional Remarks'], inplace=True)
dataframe_collections = [each_dataframe for elementName, each_dataframe in coverages_df.groupby(by=['elementName'])]

def process_environment():
    dictionary_list = []
    for each_dataframe in dataframe_collections:
        choice_level_dataframe = [each_choice for elementName, each_choice in each_dataframe.groupby(by=['priority'])]
        choice_priorities_dataframe_list = []
        for each_choice in choice_level_dataframe:
            carrier_section_df = each_choice[['priority','enabled','carrierChoiceCode','carrierCode','integrationType','products','states']]
            carrier_section_df['products'] = [d.split(',') for d in carrier_section_df['products']]
            carrier_section_df['states'] = [d.split(',') for d in carrier_section_df['states']]
            carrier_df = carrier_section_df[['enabled','carrierChoiceCode','carrierCode','integrationType','products','states']]
            carrier_df['carrierChoiceCode'] = [None if type(d) == float else d for d in carrier_df['carrierChoiceCode']]
            carrier_df['enabled'] = [None if type(d) == float else True if d.lower() == 'true' else False for d in carrier_df['enabled']]
            carrier_section_df['carriers'] = carrier_df.to_dict(orient='records')
            carrier_section_df.drop(columns=['enabled','carrierChoiceCode','carrierCode','integrationType','products','states'], inplace=True)
            carrier_section_df = carrier_section_df.groupby('priority').agg({'carriers': lambda x: x.tolist()}).reset_index()
            each_choice.drop(columns=['carrierChoiceCode','carrierCode','integrationType','states'], inplace=True)
            each_choice.drop_duplicates(inplace=True)
            each_choice = each_choice.merge(carrier_section_df, how='left', on='priority')
            
            choice_section_df = each_choice[['elementName','priority', 'name', 'value', 'carriers']]
            choice_df = choice_section_df[['priority', 'name', 'value', 'carriers']]
            choice_df['name'] = [None if type(d) == float else d for d in choice_df['name']]
            choice_df['value'] = [None if type(d) == float else d for d in choice_df['value']]
            choice_section_df['choices'] = choice_df.to_dict(orient='records')
            choice_section_df.drop(columns=['name','value','carriers'], inplace=True)
            choice_priorities_dataframe_list.append(choice_section_df)
        
        all_choices = pd.concat(choice_priorities_dataframe_list)

        each_elementName_df = each_dataframe[['elementName','label','coverage-priority','inputType','products','priority','calculation','vehicleSpecific']]
        each_elementName_df.drop_duplicates(subset='priority',inplace=True)
        each_elementName_df = each_elementName_df.merge(all_choices, how='left', on=['elementName','priority'])
        each_elementName_df.drop(columns='priority', inplace=True)
        each_elementName_df.rename(columns={'coverage-priority':'priority'}, inplace=True)
        
        each_elementName_df = each_elementName_df.groupby(['elementName','label','inputType','priority','products','calculation','vehicleSpecific']).agg({'choices': lambda x : x.tolist()}).reset_index()

        is_calculation = each_dataframe['calculation'].unique()
        is_calculation = True if ",".join(is_calculation).lower() == 'true' else False
        if is_calculation:
            calculation_df = each_dataframe[['elementName','parentElementName','range_min','range_max','range_gap','range_unit']]
            calculation_df.drop_duplicates(keep='first', inplace=True)
            range_df = calculation_df[['range_min', 'range_max', 'range_gap', 'range_unit']]
            range_df.rename(columns={'range_min':'min','range_max':'max','range_gap':'gap','range_unit':'unit'}, inplace=True)
            calculation_df['range'] = range_df.to_dict(orient='records')
            calculation_df.drop(columns=['range_min','range_max','range_gap','range_unit'], inplace=True)
            each_elementName_df = each_elementName_df.merge(calculation_df, how='left', on='elementName')

        get_agencyStandard = agencyStandards_df[agencyStandards_df['elementName'].isin(each_elementName_df['elementName'])]

        if get_agencyStandard.empty:
            print("AGENCY STANDARD NOT FOUND FOR ELEMENT NAME", each_elementName_df['elementName'].values)
        else:
            agency_df = get_agencyStandard[['states', 'value']]
            for index, row in agency_df.iterrows():
                row['states'] = row['states'].split(",")
            get_agencyStandard['agencyStandards'] = agency_df.to_dict(orient='records')
            get_agencyStandard.drop(columns=['states','value','products'], inplace=True)
            get_agencyStandard = get_agencyStandard.groupby('elementName').agg({'agencyStandards': lambda x : x.tolist()}).reset_index()
            each_elementName_df = each_elementName_df.merge(get_agencyStandard, how='left', on='elementName')

        each_elementName_df['products'] = [d.split(',') for d in each_elementName_df['products']]
        each_elementName_df['vehicleSpecific'] = [True if d.lower() == 'true' else False for d in each_elementName_df['vehicleSpecific']]
        each_elementName_df['calculation'] = [True if d.lower() == 'true' else False for d in each_elementName_df['calculation']]
        each_elementName_df['priority'] = [int(d) for d in each_elementName_df['priority']]
        each_elementName_df['_id'] = each_elementName_df['elementName']
        id_column = each_elementName_df.pop('_id')
        each_elementName_df.insert(0, '_id', id_column)
        if each_elementName_df['inputType'].values == "CURRENCY":
            each_elementName_df.drop(columns=['choices'], inplace= True)
        each_schema = each_elementName_df.to_dict(orient='records')
        dictionary_list.append(each_schema)
    return dictionary_list

query = json.dumps(json.dumps({'products':lob})).strip('\"')
outFile = "md_pl_coverage_dev_backup_"+lob+"_"+datetime.today().strftime('%Y_%m_%d_%H_%M_%S')+".json"
os.system('mongoexport {} --db=phoenixDB --collection=md_pl_coverage --query="{}" --out="{}" --jsonArray --pretty'.format(connectionString, query ,outFile))

list_schema = process_environment()
flat_list = [item for sublist in list_schema for item in sublist]
json_dumps = json.dumps(flat_list, indent=2)

with open('md_pl_coverage_'+lob+'_v'+file_version+'.json', 'w') as writer:
    writer.write(json_dumps)

if DEPLOY == True:
    os.system('mongoimport {} --db=phoenixDB --collection=md_pl_coverage --file={} --jsonArray --mode=upsert'.format(connectionString,'md_pl_coverage_'+lob+'_v'+file_version+'.json'))
    os.system('mongoimport {} --db=sageDB --collection=md_pl_coverage --file={} --jsonArray --mode=upsert'.format(connectionString,'md_pl_coverage_'+lob+'_v'+file_version+'.json'))
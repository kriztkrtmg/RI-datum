# Introduction 
This repo contains all the scripts used by data team for deployment and migration. It also contains yml files for data pipelines. The following sections describes the usage of each of the pipeline.

# Project Datum Pipelines
We have a total of 6 pipelines implemented for deployment and migration. They are named as follows
1.	**project-datum-deploy-pl-auto**
2.	**project-datum-deploy-pl-home**
3.	**project-datum-qa-migration**
4.	**project-datum-uat-migration**
5.  **project-datum-migrate-collection**
6.  **project-datum-migrate-collection-via-query**

## project-datum-deploy-pl-auto
This pipeline is responsible for deploying *questions*, *choices* and *coverages* for Personal Line, **AUTO**. It takes the required csvs form **DataSOT** repo and required scripts from **project-datum** repo, zips them into **datum.zip** and uploads it to S3 bucket for execution. The directory structure for **datum** for this pipeline looks as follows:\
**Tree**:
 ```
├── datum
   ├── appspec.yml
   ├── coverage.py
   ├── csv
   │   ├── AgencyStandards.csv
   │   ├── Choices.csv
   │   ├── Coverages.csv
   │   ├── DEFAULT COVERAGES.csv
   │   ├── Questions.csv
   │   └── carrierSpecificFilter.csv
   ├── pl_schema_generator.py
   ├── requirements.txt
   └── scripts
       ├── deploy.sh
       ├── install_dependencies.sh
       ├── mongo_backup.sh
       └── permission.sh
```
\
**Trigger**: *Manual*
## project-datum-deploy-pl-home
This pipeline is responsible for deploying *questions*, *choices* and *coverages* for Personal Line, **HOME**. It takes the required csvs form **DataSOT** repo and required scripts from **project-datum** repo, zips them into **datum.zip** and uploads it to S3 bucket for execution. The directory structure for **datum** for this pipeline looks as follows:\
**Tree**:
 ```
├── datum
   ├── appspec.yml
   ├── coverage.py
   ├── csv
   │   ├── AgencyStandards.csv
   │   ├── Choices.csv
   │   ├── Coverages.csv
   │   ├── DEFAULT COVERAGES.csv
   │   ├── Questions.csv
   │   └── carrierSpecificFilter.csv
   ├── pl_schema_generator.py
   ├── requirements.txt
   └── scripts
       ├── deploy.sh
       ├── install_dependencies.sh
       ├── mongo_backup.sh
       └── permission.sh
```
\
**Trigger**: *Manual*

## project-datum-qa-migartion
This pipeline is responsible for migrating collections from *DEV* environment to *QA* environment. The collections it will migrate has been provided as a dictionary configuration in the script *environment_migration.py*. The collections includes:
1. *md_choice_api_configurations* -> ['qaPhoenixDB']
2. *md_carrierInformation* -> ['qaPhoenixDB', 'qaRatingDB']
3. *md_choice_conditions* -> ['qaPhoenixDB']
4. *md_choices* -> ['qaPhoenixDB', 'qaRatingDB']
5. *md_default_coverages* -> ['qaPhoenixDB']
6. *md_ezlynx_templates* -> ['qaRatingDB']
7. *md_headers* -> ['qaPhoenixDB']
8. *md_industry_occupation_mapping* -> ['qaRatingDB']
9. *md_line_of_business* -> ['qaPhoenixDB']
10. *md_pl_coverage* -> ['qaPhoenixDB']
11. *md_questions* -> ['qaPhoenixDB']
12. *Rating_authorization_config* -> ['qaRatingDB']
13. *Rating_fetch_quotes_config* -> ['qaRatingDB']
14. *Rating_post_processing_config* -> ['qaRatingDB']
15. *Rating_pre_processing_config* -> ['qaRatingDB']
16. *Rating_template* -> ['qaRatingDB']

It takes the required scripts from **project-datum** repo, zips them into **datum.zip** and uploads it to S3 bucket for execution. The directory structure for **datum** for this pipeline looks as follows:\
**Tree**:
 ```
├── datum
   ├── appspec.yml
   ├── environment_migration.py
   ├── requirements.txt
   └── scripts
       ├── deploy.sh
       ├── install_dependencies.sh
       ├── mongo_backup.sh
       └── permission.sh
```
\
**Trigger**: *Manual*

## project-datum-uat-migartion
This pipeline is responsible for migrating collections from *QA* environment to *UAT* environment. The collections it will migrate has been provided as a dictionary configuration in the script *environment_migration.py*. The collections includes:
1. *md_choice_api_configurations* -> ['uatPhoenixDB']
2. *md_carrierInformation* -> ['uatPhoenixDB', 'uatRatingDB']
3. *md_choice_conditions* -> ['uatPhoenixDB']
4. *md_choices* -> ['uatPhoenixDB', 'uatRatingDB']
5. *md_default_coverages* -> ['uatPhoenixDB']
6. *md_ezlynx_templates* -> ['uatRatingDB']
7. *md_headers* -> ['uatPhoenixDB']
8. *md_industry_occupation_mapping* -> ['uatRatingDB']
9. *md_line_of_business* -> ['uatPhoenixDB']
10. *md_pl_coverage* -> ['uatPhoenixDB']
11. *md_questions* -> ['uatPhoenixDB']
12. *Rating_authorization_config* -> ['uatRatingDB']
13. *Rating_fetch_quotes_config* -> ['uatRatingDB']
14. *Rating_post_processing_config* -> ['uatRatingDB']
15. *Rating_pre_processing_config* -> ['uatRatingDB']
16. *Rating_template* -> ['uatRatingDB']

It takes the required scripts from **project-datum** repo, zips them into **datum.zip** and uploads it to S3 bucket for execution. The directory structure for **datum** for this pipeline looks as follows:\
**Tree**:
 ```
├── datum
   ├── appspec.yml
   ├── environment_migration.py
   ├── requirements.txt
   └── scripts
       ├── deploy.sh
       ├── install_dependencies.sh
       ├── mongo_backup.sh
       └── permission.sh
```
\
**Trigger**: *Manual*

## project-datum-migrate-collection
This pipeline is responsible for migrating one or more collections to upper environment. The pipeline has two variables **Environment** (*qa or uat*) and **Collections** (*a space seperated name of collections that is to be migrated*).

It takes the required scripts from **project-datum** repo, zips them into **datum.zip** and uploads it to S3 bucket for execution. The directory structure for **datum** for this pipeline looks as follows:\
**Tree**:
 ```
├── datum
   ├── appspec.yml
   ├── environment_migration.py
   ├── requirements.txt
   └── scripts
       ├── deploy.sh
       ├── install_dependencies.sh
       ├── mongo_backup.sh
       └── permission.sh
```
\
**Trigger**: *Manual*

## project-datum-migrate-collection-via-query
This pipeline is responsible for migrating only those documents filtered by a query for only one collection to upper environment. The pipeline has three variables **Environment** (*qa or uat*), **Collection** (*a single collection to be migrated*) and **Query** (*valid escaped json query*).

It takes the required scripts from **project-datum** repo, zips them into **datum.zip** and uploads it to S3 bucket for execution. The directory structure for **datum** for this pipeline looks as follows:\
**Tree**:
 ```
├── datum
   ├── appspec.yml
   ├── environment_migration.py
   ├── requirements.txt
   └── scripts
       ├── deploy.sh
       ├── install_dependencies.sh
       ├── mongo_backup.sh
       └── permission.sh
```
\
**Trigger**: *Manual*

# Commission Statement Details
**Make sure to add config.ini within the same path of python scripts under CommissionStatementDetails folder.**
*Content inside config.ini should be in the below format.*
```
[prod]
UN = username
PW = password
TKN = security token

[qa]
UN = username
PW = password
TKN = token
```

# Make sure to select same org for one complete operation

**After config.ini file creation, run csv_commission_statement_details.py to generate csv metadata for Commission_Statement_Details__c object**
```
python3 csv_commission_statement_details.py -env prod
```

**Generated csv metadata will be inserted to Commission_Statement_Details__c object by running dml_commission_statement_details.py**
```
python3 dml_commission_statement_details.py -env prod
```
*This script will first deletes all existing records and then inserts csv metadata generated by csv_commission_statement_details.py.*
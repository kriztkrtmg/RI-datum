#!/bin/bash

# Mongo config to backup
URI="mongodb://rgdadmin:07frSJ47F6WOn8UV@localhost:27017"
BACKUP_FOLDER=dev_backup

# S3 config
BUCKET=uat-mongodb-snapshot
FILE=backup-"`date "+%F-%T"`"

# Backup directory
DEST=/home/ubuntu/mongo_dump/$BACKUP_FOLDER

phoenix_collections=('md_choice_api_configurations' 'md_choice_conditions' 'md_choices' 'md_default_coverages' 'md_headers' 'md_line_of_business' 'md_lookup_api_configurations' 'md_ncci_drilldowns' 'md_pl_coverage' 'md_questions' 'vehicle_attribute')

rating_collection=('md_carrierInformation' 'md_ezlynx_templates' 'md_industry_occupation_mapping')

for collection in "${phoenix_collections[@]}"
do
    # Dump mongo
    mongodump --uri=$URI --authenticationDatabase=admin --db=devPhoenixDB --collection=$collection --out=$DEST --gzip
done

for collection in "${rating_collection[@]}"
do
    # Dump mongo
    mongodump --uri=$URI --authenticationDatabase=admin --db=devRatingDB --collection=$collection --out=$DEST --gzip
done

# Upload to s3
aws s3 cp $DEST/ s3://$BUCKET/$BACKUP_FOLDER/$FILE --recursive --acl public-read

# Remove backup directory
rm -rf /home/ubuntu/mongo_dump/

# All done
echo "Backup available at https://s3.amazonaws.com/$BUCKET/"
#!/bin/bash

# Mongo config to backup
URI="mongodb://rgdadmin:07frSJ47F6WOn8UV@localhost:27017"
DB=uatPhoenixDB
BACKUP_FOLDER=uat_backup

# S3 config
BUCKET=uat-mongodb-snapshot
FILE=backup-"`date "+%F-%T"`"

# Backup directory
DEST=/home/ubuntu/mongo_dump/$BACKUP_FOLDER

collections=('md_questions' 'md_pl_coverage' 'md_choices', 'md_line_of_business', 'md_choice_api_configurations', 'md_carrierInformation')
for collection in "${collections[@]}"
do
    # Dump mongo
    mongodump --uri=$URI --authenticationDatabase=admin --db=$DB --collection=$collection --out=$DEST --gzip
done

# Upload to s3
aws s3 cp $DEST/$DB/ s3://$BUCKET/$BACKUP_FOLDER/$FILE/ --recursive --acl public-read

# Remove backup directory
rm -rf /home/ubuntu/mongo_dump/

# All done
echo "Backup available at https://s3.amazonaws.com/$BUCKET/"
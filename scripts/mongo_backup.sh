#!/bin/bash

# Mongo config to backup
URI="mongodb://rgdadmin:07frSJ47F6WOn8UV@localhost:27017"
DB=devPhoenixDB

# S3 config
BUCKET=uat-mongodb-snapshot
FILE=backup-"`date "+%F-%T"`"

# Backup directory
DEST=/home/ubuntu/mongo_dump

# Dump mongo
mongodump --uri=$URI --authenticationDatabase=admin --db=$DB --out=$DEST --gzip

# Upload to s3
aws s3 cp $DEST/$DB/ s3://$BUCKET/$FILE/ --recursive --acl public-read

# Remove backup directory
rm -rf $DEST

# All done
echo "Backup available at https://s3.amazonaws.com/$BUCKET/"
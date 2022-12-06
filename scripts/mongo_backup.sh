#!/bin/bash
mongodump --uri="mongodb://rgdadmin:07frSJ47F6WOn8UV@localhost:27017" --authenticationDatabase=admin --db=dataDB --out=/home/ubuntu/mongo_dump/ --gzip
aws s3 cp /home/ubuntu/mongo_dump/dataDB/ s3://uat-mongodb-snapshot/backup-"`date "+%F-%T"`"/ --recursive --acl public-read
rm -rf /home/ubuntu/mongo_dump/
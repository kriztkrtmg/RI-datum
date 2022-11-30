#!/bin/bash
mongodump --uri="mongodb://rgdadmin:07frSJ47F6WOn8UV@localhost:27017" --authenticationDatabase=admin --db=dataDB --out=/home/ubuntu/mongo_dump/backup-"`date "+%F-%T"`" --gzip
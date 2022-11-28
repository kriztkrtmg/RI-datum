#!/bin/bash

echo "Running Deployment..."
echo "$PWD"
python /home/ubuntu/datum/pl_schema_generator.py -l AUTO -q -c -co
echo "Deployed"
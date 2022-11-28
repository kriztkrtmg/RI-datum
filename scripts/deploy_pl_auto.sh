#!/bin/bash

echo "Running Deployment..."
echo "$PWD"
python ./pl_schema_generator.py -l AUTO -q -c -co
echo "Deployed"
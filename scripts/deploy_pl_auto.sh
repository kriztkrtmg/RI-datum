#!/bin/bash

echo "Running Deployment..."
python ../pl_schema_generator.py -l AUTO -q -c -co
echo "Deployed"
#!/bin/bash

echo "Running Deployment..."
python cl_schema_generator.py -q -c -co
echo "Deployed"
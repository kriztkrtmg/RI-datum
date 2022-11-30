#!/bin/bash

echo "Running Deployment..."
python pl_schema_generator.py -l HOME -q -c -co
echo "Deployed"
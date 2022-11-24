#!/bin/bash
echo "Installing Python Dependencies..."
python -m pip install -r ../requirements.tx
echo "Python Dependencies are Installed"

echo "Running Deployment..."
python pl_schema_generator.py -l HOME -q -c -co
echo "Deployed"
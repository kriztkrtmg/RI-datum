#!/bin/bash
echo "Installing Python Dependencies..."
python -m pip install -r ../requirements.tx
echo "Python Dependencies are Installed"

echo "Running Deployment..."
python cl_schema_generator.py -q -c -co
echo "Deployed"
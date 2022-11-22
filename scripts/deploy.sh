#!/bin/bash
echo "Installing Python Dependencies..."
python -m pip install -r ../requirements.tx
echo "Python Dependencies are Installed"

echo "Running Deployment..."
python ../PL_AUTO/pl_question_schema_gen_auto_v4.py -if ../PL_AUTO/*.xlsx -fv 1.25
echo "Deployed"
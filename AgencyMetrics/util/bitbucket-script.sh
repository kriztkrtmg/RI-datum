#!/bin/bash

run_script() {
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
    
    mkdir -p snapshot/{Config,Connector,Extractor,Loader,util}
    cp -rf AgencyMetrics/Connector/*.py snapshot/Connector/
    cp -rf AgencyMetrics/Extractor/*.py snapshot/Extractor/
    cp -rf AgencyMetrics/Loader/*.py snapshot/Loader/
    cp -rf AgencyMetrics/util/*.py snapshot/util/

    cp -rf AgencyMetrics/agency_metrics_runner.py snapshot/
    cp -rf AgencyMetrics/lambda_handler.py snapshot/
    cp -rf AgencyMetrics/requirements.txt snapshot/
    cp -rf AgencyMetrics/Dockerfile snapshot/

    echo "[SF-PROD]" > snapshot/Config/agency_config.ini
    echo "password = ${SF_PWD_PROD}" >> snapshot/Config/agency_config.ini
    echo "username = ${SF_UN_PROD}" >> snapshot/Config/agency_config.ini
    echo "token = ${SF_TKN_PROD}" >> snapshot/Config/agency_config.ini

    # echo "[SF-QA]" >> snapshot/Config/agency_config.ini
    # echo "username = ${SF_UN_QA}" >> snapshot/Config/agency_config.ini
    # echo "password = ${SF_PWD_QA}" >> snapshot/Config/agency_config.ini
    # echo "token = ${SF_TKN_QA}" >> snapshot/Config/agency_config.ini

    echo "[SUPABASE-PROD]" >> snapshot/Config/agency_config.ini
    echo "url = ${SUPABASE_URL_PROD}" >> snapshot/Config/agency_config.ini
    echo "key = ${SUPABASE_KEY_PROD}" >> snapshot/Config/agency_config.ini

    echo "[SUPABASE-QA]" >> snapshot/Config/agency_config.ini
    echo "url = ${SUPABASE_URL_QA}" >> snapshot/Config/agency_config.ini
    echo "key = ${SUPABASE_KEY_QA}" >> snapshot/Config/agency_config.ini
}

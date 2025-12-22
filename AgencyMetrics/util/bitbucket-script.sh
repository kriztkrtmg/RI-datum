#!/bin/bash

run_script() {
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

    mkdir -p snapshot/{Config,Connector,Extractor,Loader,Transformer,util}

    cp -rf "${PROJECT_ROOT}/AgencyMetrics/Connector/"*.py snapshot/Connector/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/Extractor/"*.py snapshot/Extractor/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/Loader/"*.py snapshot/Loader/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/Transformer/"*.py snapshot/Transformer/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/util/"*.py snapshot/util/

    cp -rf "${PROJECT_ROOT}/AgencyMetrics/agency_metrics_runner.py" snapshot/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/lambda_handler.py" snapshot/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/requirements.txt" snapshot/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/DockerFile" snapshot/Dockerfile

    echo "[SF-PROD]" > snapshot/Config/agency_config.ini
    echo "username = ${SF_UN_PROD}" >> snapshot/Config/agency_config.ini
    echo "password = ${SF_PWD_PROD}" >> snapshot/Config/agency_config.ini
    echo "token = ${SF_TKN_PROD}" >> snapshot/Config/agency_config.ini

    echo "[SF-QA]" >> snapshot/Config/agency_config.ini
    echo "username = ${SF_UN_QA}" >> snapshot/Config/agency_config.ini
    echo "password = ${SF_PWD_QA}" >> snapshot/Config/agency_config.ini
    echo "token = ${SF_TKN_QA}" >> snapshot/Config/agency_config.ini

    echo "[SF-DEV]" >> snapshot/Config/agency_config.ini
    echo "username = ${SF_UN_DEV}" >> snapshot/Config/agency_config.ini
    echo "password = ${SF_PWD_DEV}" >> snapshot/Config/agency_config.ini
    echo "token = ${SF_TKN_DEV}" >> snapshot/Config/agency_config.ini

    echo "[SUPABASE-PROD]" >> snapshot/Config/agency_config.ini
    echo "url = ${SUPABASE_URL_PROD}" >> snapshot/Config/agency_config.ini
    echo "key = ${SUPABASE_KEY_PROD}" >> snapshot/Config/agency_config.ini

    echo "[SUPABASE-QA]" >> snapshot/Config/agency_config.ini
    echo "url = ${SUPABASE_URL_QA}" >> snapshot/Config/agency_config.ini
    echo "key = ${SUPABASE_KEY_QA}" >> snapshot/Config/agency_config.ini

    echo "[SUPABASE-DEV]" >> snapshot/Config/agency_config.ini
    echo "url = ${SUPABASE_URL_DEV}" >> snapshot/Config/agency_config.ini
    echo "key = ${SUPABASE_KEY_DEV}" >> snapshot/Config/agency_config.ini
}

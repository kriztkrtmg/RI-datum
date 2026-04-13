#!/bin/bash

# GitHub Actions equivalent of bitbucket-script.sh
#
# Stages source files into a clean snapshot/ build directory and writes
# agency_config.ini from environment variables that are injected by the
# calling GitHub Actions workflow step via its `env:` block.
#
# REQUIRED environment variables (set as GitHub repository secrets and
# mapped in the workflow step's `env:` section):
#
#   Salesforce
#     SF_UN_PROD   SF_PWD_PROD   SF_TKN_PROD
#     SF_UN_QA     SF_PWD_QA     SF_TKN_QA
#     SF_UN_DEV    SF_PWD_DEV    SF_TKN_DEV
#
#   Supabase
#     SUPABASE_URL_PROD   SUPABASE_KEY_PROD
#     SUPABASE_URL_QA     SUPABASE_KEY_QA
#     SUPABASE_URL_DEV    SUPABASE_KEY_DEV
#
# DO NOT modify bitbucket-script.sh — this file exists so that GitHub
# changes never affect the Bitbucket pipeline.

run_script() {
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

    echo "--- github-script.sh: staging source files ---"
    echo "SCRIPT_DIR  : $SCRIPT_DIR"
    echo "PROJECT_ROOT: $PROJECT_ROOT"

    mkdir -p snapshot/{Config,Connector,Extractor,Loader,Transformer,util}

    cp -rf "${PROJECT_ROOT}/AgencyMetrics/Connector/"*.py  snapshot/Connector/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/Extractor/"*.py  snapshot/Extractor/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/Loader/"*.py     snapshot/Loader/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/Transformer/"*.py snapshot/Transformer/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/util/"*.py       snapshot/util/

    cp -rf "${PROJECT_ROOT}/AgencyMetrics/agency_metrics_runner.py" snapshot/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/lambda_handler.py"        snapshot/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/requirements.txt"         snapshot/
    cp -rf "${PROJECT_ROOT}/AgencyMetrics/DockerFile"               snapshot/Dockerfile

    echo "--- github-script.sh: writing agency_config.ini ---"

    # Validate that required secrets were actually injected (fail fast with a
    # clear message rather than silently building a broken image).
    MISSING=()
    for VAR in SF_UN_PROD SF_PWD_PROD SF_TKN_PROD \
                SF_UN_QA  SF_PWD_QA  SF_TKN_QA   \
                SF_UN_DEV SF_PWD_DEV SF_TKN_DEV; do
        [ -z "${!VAR}" ] && MISSING+=("$VAR")
    done

    if [ ${#MISSING[@]} -gt 0 ]; then
        echo "ERROR: The following required secrets are empty or not mapped in the workflow env: block:"
        printf '  - %s\n' "${MISSING[@]}"
        echo "Add them to the workflow step's env: section, e.g.:"
        echo "  SF_UN_PROD: \${{ secrets.SF_UN_PROD }}"
        exit 1
    fi

    echo "[SF-PROD]"  > snapshot/Config/agency_config.ini
    echo "username = ${SF_UN_PROD}"  >> snapshot/Config/agency_config.ini
    echo "password = ${SF_PWD_PROD}" >> snapshot/Config/agency_config.ini
    echo "token = ${SF_TKN_PROD}"    >> snapshot/Config/agency_config.ini

    echo "[SF-QA]"  >> snapshot/Config/agency_config.ini
    echo "username = ${SF_UN_QA}"  >> snapshot/Config/agency_config.ini
    echo "password = ${SF_PWD_QA}" >> snapshot/Config/agency_config.ini
    echo "token = ${SF_TKN_QA}"    >> snapshot/Config/agency_config.ini

    echo "[SF-DEV]" >> snapshot/Config/agency_config.ini
    echo "username = ${SF_UN_DEV}"  >> snapshot/Config/agency_config.ini
    echo "password = ${SF_PWD_DEV}" >> snapshot/Config/agency_config.ini
    echo "token = ${SF_TKN_DEV}"    >> snapshot/Config/agency_config.ini

    echo "[SUPABASE-PROD]" >> snapshot/Config/agency_config.ini
    echo "url = ${SUPABASE_URL_PROD}" >> snapshot/Config/agency_config.ini
    echo "key = ${SUPABASE_KEY_PROD}" >> snapshot/Config/agency_config.ini

    echo "[SUPABASE-QA]" >> snapshot/Config/agency_config.ini
    echo "url = ${SUPABASE_URL_QA}" >> snapshot/Config/agency_config.ini
    echo "key = ${SUPABASE_KEY_QA}" >> snapshot/Config/agency_config.ini

    echo "[SUPABASE-DEV]" >> snapshot/Config/agency_config.ini
    echo "url = ${SUPABASE_URL_DEV}" >> snapshot/Config/agency_config.ini
    echo "key = ${SUPABASE_KEY_DEV}" >> snapshot/Config/agency_config.ini

    echo "--- github-script.sh: snapshot directory ready ---"
}

print_masked_config() {
    # Prints agency_config.ini with sensitive values replaced by ***.
    # Usernames and URLs (from repository variables) are shown as-is.
    # Passwords, tokens, and keys (from repository secrets) are masked.
    CONFIG_FILE="snapshot/Config/agency_config.ini"
    echo "--- agency_config.ini (sensitive values masked) ---"
    while IFS= read -r line; do
        key=$(echo "$line" | cut -d'=' -f1 | tr -d ' ')
        case "$key" in
            password|token|key)
                echo "${key} = ***"
                ;;
            *)
                echo "$line"
                ;;
        esac
    done < "$CONFIG_FILE"
    echo "--- end agency_config.ini ---"
}

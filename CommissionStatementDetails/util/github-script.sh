#!/bin/bash

# GitHub Actions staging script for the Commission Statement Details Lambda.
#
# Stages source files into a clean snapshot/ build directory and writes
# config.ini from environment variables that are injected by the calling
# GitHub Actions workflow step via its `env:` block.
#
# REQUIRED environment variables (set as GitHub repository secrets/variables
# and mapped in the workflow step's `env:` section):
#
#   Salesforce (prod only today)
#     SF_UN_PROD   SF_PWD_PROD   SF_TKN_PROD
#
# The config.ini shape matches what csd_for_pipeline_run_v4.py expects
# (see its get_connection() - a `[prod]` section with UN/PW/TKN keys).
# Do NOT change the section name or keys without updating that script.

run_script() {
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

    echo "--- github-script.sh: staging source files ---"
    echo "SCRIPT_DIR  : $SCRIPT_DIR"
    echo "PROJECT_ROOT: $PROJECT_ROOT"

    rm -rf snapshot
    mkdir -p snapshot

    cp -rf "${PROJECT_ROOT}/CommissionStatementDetails/requirements.txt"           snapshot/
    cp -rf "${PROJECT_ROOT}/CommissionStatementDetails/connection.py"              snapshot/
    cp -rf "${PROJECT_ROOT}/CommissionStatementDetails/queries_and_configs.py"     snapshot/
    cp -rf "${PROJECT_ROOT}/CommissionStatementDetails/csd_for_pipeline_run_v4.py" snapshot/
    cp -rf "${PROJECT_ROOT}/CommissionStatementDetails/lambda_handler.py"          snapshot/
    cp -rf "${PROJECT_ROOT}/CommissionStatementDetails/Dockerfile"                 snapshot/Dockerfile

    echo "--- github-script.sh: writing config.ini ---"

    MISSING=()
    for VAR in SF_UN_PROD SF_PWD_PROD SF_TKN_PROD; do
        [ -z "${!VAR}" ] && MISSING+=("$VAR")
    done

    if [ ${#MISSING[@]} -gt 0 ]; then
        echo "ERROR: The following required secrets are empty or not mapped in the workflow env: block:"
        printf '  - %s\n' "${MISSING[@]}"
        echo "Add them to the workflow step's env: section, e.g.:"
        echo "  SF_UN_PROD: \${{ vars.SF_UN_PROD }}"
        exit 1
    fi

    echo "[prod]"          > snapshot/config.ini
    echo "UN = ${SF_UN_PROD}"  >> snapshot/config.ini
    echo "PW = ${SF_PWD_PROD}" >> snapshot/config.ini
    echo "TKN = ${SF_TKN_PROD}" >> snapshot/config.ini

    echo "--- github-script.sh: snapshot directory ready ---"
}

print_masked_config() {
    # Prints config.ini with sensitive values replaced by ***.
    # Usernames (repository variables) shown as-is; PW/TKN masked.
    CONFIG_FILE="snapshot/config.ini"
    echo "--- config.ini (sensitive values masked) ---"
    while IFS= read -r line; do
        key=$(echo "$line" | cut -d'=' -f1 | tr -d ' ')
        case "$key" in
            PW|TKN)
                echo "${key} = ***"
                ;;
            *)
                echo "$line"
                ;;
        esac
    done < "$CONFIG_FILE"
    echo "--- end config.ini ---"
}

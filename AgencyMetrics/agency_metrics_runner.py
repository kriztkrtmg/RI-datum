import argparse
import pandas as pd
from util.logger_config import logger
from Connector.connector import Connector
from Extractor.data_extractor import DataExtractor
from Transformer.data_transformer import DataTransformer
from Loader.data_loader import DataLoader
from Loader.s3_loader import S3Loader
import sys
import traceback
from datetime import datetime
import os
import time

parser = argparse.ArgumentParser(description="Salesforce Agency Metrics Snapshot Project")
parser.add_argument('--source_env', '-src_env', choices=['prod','qa'], default='prod')
parser.add_argument('--destination_env', '-dest_env', choices=['prod','qa', 'dev'], default='dev')
parser.add_argument('--destination_org', '-dest_org', choices=['salesforce','supabase'], default='salesforce')
parser.add_argument('--test_data_flag', '-test', choices=['true','false'], default='true')

args = parser.parse_args()
src_env, dest_env, dest_org, test_data_flag = args.source_env, args.destination_env, args.destination_org, args.test_data_flag


# ---------------------------------------------------------------------------
# Debug helpers — all output is flushed immediately so CloudWatch captures it
# in real time rather than buffering until process exit.
# ---------------------------------------------------------------------------

def _ts() -> str:
    """Return a compact UTC timestamp string for log prefixes."""
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def dlog(msg: str) -> None:
    """Print a debug line to stdout with a timestamp, flushed immediately."""
    print(f"[{_ts()}] {msg}", flush=True)
    logger.info(msg)


def phase_header(number: int, total: int, title: str) -> None:
    """Print a clearly visible phase banner to CloudWatch."""
    bar = "=" * 60
    dlog(bar)
    dlog(f"  PHASE {number}/{total}: {title}")
    dlog(bar)


def phase_footer(title: str, elapsed: float) -> None:
    dlog(f"  ✓ {title} completed in {elapsed:.2f}s")
    dlog("-" * 60)


def summarise_extracted(extracted_data: dict) -> None:
    """Log a row-count table for every query group returned by the extractor."""
    dlog("  EXTRACTION SUMMARY:")
    for group_name, query_dict in extracted_data.items():
        dlog(f"    [{group_name}]")
        for query_key, df in query_dict.items():
            row_count = len(df) if df is not None and not df.empty else 0
            dlog(f"      • {query_key:<45} → {row_count:>5} rows")


def summarise_transformed(transformed_data: dict) -> None:
    """Log a row-count table for every object returned by the transformer."""
    dlog("  TRANSFORMATION SUMMARY:")
    for object_name, df in transformed_data.items():
        row_count = len(df) if df is not None and not df.empty else 0
        col_count = len(df.columns) if df is not None and not df.empty else 0
        dlog(f"    • {object_name:<50} → {row_count:>5} rows, {col_count} cols")


if __name__ == "__main__":
    run_start = time.time()
    phase_timings: dict = {}
    output_folder = None

    # ------------------------------------------------------------------
    # BOOT BANNER
    # ------------------------------------------------------------------
    dlog("=" * 60)
    dlog("  AGENCY METRICS RUNNER — STARTING")
    dlog(f"  Run timestamp : {_ts()}")
    dlog(f"  Source env    : {src_env}")
    dlog(f"  Dest env      : {dest_env}")
    dlog(f"  Dest org      : {dest_org}")
    dlog(f"  Test data     : {test_data_flag}")
    dlog("=" * 60)

    try:

        # ------------------------------------------------------------------
        # PHASE 1: CONNECTOR INITIALIZATION
        # ------------------------------------------------------------------
        phase_header(1, 4, "CONNECTOR INITIALIZATION")
        t0 = time.time()

        dlog(f"  Initializing Connector (src={src_env}, dest={dest_env}, org={dest_org})...")
        connector = Connector(src_env, dest_env, dest_org)
        dlog(f"  Connector object created.")

        dlog(f"  Authenticating Salesforce SOURCE connector ({src_env})...")
        sf_source = connector.get_salesforce_connector(src_env, "source")
        dlog(f"  ✓ Salesforce SOURCE authenticated  → instance: {getattr(sf_source, 'sf_instance', 'N/A')}")

        phase_timings["1_connector"] = time.time() - t0
        phase_footer("CONNECTOR INITIALIZATION", phase_timings["1_connector"])

        # ------------------------------------------------------------------
        # PHASE 2: DATA EXTRACTION
        # ------------------------------------------------------------------
        phase_header(2, 4, "DATA EXTRACTION")
        t0 = time.time()

        dlog("  Creating DataExtractor...")
        extractor = DataExtractor(sf_source)
        total_queries = sum(len(q) for q in extractor.query_registry.values())
        dlog(f"  Query registry loaded: {len(extractor.query_registry)} groups, {total_queries} total queries")

        for group_name, queries in extractor.query_registry.items():
            dlog(f"    Group '{group_name}': {list(queries.keys())}")

        dlog("  Starting extract_data()...")
        extracted_data = extractor.extract_data()
        dlog("  extract_data() returned.")
        summarise_extracted(extracted_data)

        dlog("  Fetching branch-agency mapper...")
        branch_agency_mapper = extractor.get_branch_agency_mapper()
        dlog(f"  Branch-agency mapper loaded: {len(branch_agency_mapper)} entries")

        # Initialize S3Loader and create output folders
        # s3_loader = S3Loader()
        # output_folder, output_folder_extracted, output_folder_transformed = s3_loader.create_output_folders()
        # s3_loader.save_extracted_data(extracted_data, output_folder_extracted)
        # s3_loader.upload_folder(output_folder_extracted)
        # dlog(f"  Extracted data saved to {output_folder_extracted}")

        phase_timings["2_extraction"] = time.time() - t0
        phase_footer("DATA EXTRACTION", phase_timings["2_extraction"])

        # ------------------------------------------------------------------
        # PHASE 3: DATA TRANSFORMATION
        # ------------------------------------------------------------------
        phase_header(3, 4, "DATA TRANSFORMATION")
        t0 = time.time()

        dlog(f"  Creating DataTransformer (dest_org={dest_org}, test_data_flag={test_data_flag})...")
        transformer = DataTransformer(dest_org, branch_agency_mapper, test_data_flag)
        dlog(f"  Transformer registry: {list(transformer.transformer_registry.keys())}")
        dlog(f"  Mapper function     : {transformer.mapper_function.__name__}")

        dlog("  Starting transform_data()...")
        transformed_data = transformer.transform_data(extracted_data)
        dlog("  transform_data() returned.")
        summarise_transformed(transformed_data)

        # s3_loader.save_transformed_data(transformed_data, output_folder_transformed)
        # s3_loader.upload_folder(output_folder_transformed)
        # dlog(f"  Transformed data saved to {output_folder_transformed}")

        # with pd.ExcelWriter('transformed_data_v2.xlsx') as writer:
        #     for key, df in transformed_data.items():
        #         df.to_excel(writer, sheet_name=key, index=False)

        phase_timings["3_transformation"] = time.time() - t0
        phase_footer("DATA TRANSFORMATION", phase_timings["3_transformation"])

        # ------------------------------------------------------------------
        # PHASE 4: DATA LOADING
        # ------------------------------------------------------------------
        phase_header(4, 4, "DATA LOADING")
        t0 = time.time()

        if dest_org == "salesforce":
            dlog(f"  Authenticating Salesforce DESTINATION connector ({dest_env})...")
            sf_dest = connector.get_salesforce_connector(dest_env, "destination")
            dlog(f"  ✓ Salesforce DESTINATION authenticated → instance: {getattr(sf_dest, 'sf_instance', 'N/A')}")
            loader = DataLoader(sf_dest)
        else:
            dlog(f"  Connecting to Supabase ({dest_env})...")
            loader = DataLoader(connector.get_supabase_connector(dest_env))
            dlog("  ✓ Supabase connector ready.")

        total_load_rows = sum(len(df) for df in transformed_data.values() if df is not None)
        dlog(f"  Total rows to load: {total_load_rows}")

        dlog("  Starting load_data()...")
        loader.load_data(transformed_data, dest_org)
        dlog("  load_data() returned.")

        phase_timings["4_loading"] = time.time() - t0
        phase_footer("DATA LOADING", phase_timings["4_loading"])

        # ------------------------------------------------------------------
        # FINAL SUMMARY
        # ------------------------------------------------------------------
        total_elapsed = time.time() - run_start
        dlog("=" * 60)
        dlog("  AGENCY METRICS RUNNER — COMPLETED SUCCESSFULLY")
        dlog("  PHASE TIMING BREAKDOWN:")
        dlog(f"    Phase 1 — Connector init  : {phase_timings.get('1_connector', 0):.2f}s")
        dlog(f"    Phase 2 — Extraction      : {phase_timings.get('2_extraction', 0):.2f}s")
        dlog(f"    Phase 3 — Transformation  : {phase_timings.get('3_transformation', 0):.2f}s")
        dlog(f"    Phase 4 — Loading         : {phase_timings.get('4_loading', 0):.2f}s")
        dlog(f"    ─────────────────────────────────")
        dlog(f"    TOTAL                     : {total_elapsed:.2f}s")
        dlog("=" * 60)

    except Exception as e:
        elapsed_at_failure = time.time() - run_start
        completed_phases = list(phase_timings.keys())
        error_msg = f"FATAL ERROR in agency_metrics_runner after {elapsed_at_failure:.2f}s"
        traceback_str = traceback.format_exc()

        dlog("!" * 60)
        dlog(f"  {error_msg}")
        dlog(f"  Completed phases before failure: {completed_phases if completed_phases else 'none'}")
        dlog(f"  Exception type  : {type(e).__name__}")
        dlog(f"  Exception detail: {str(e)}")
        dlog("!" * 60)

        print(error_msg, file=sys.stderr, flush=True)
        print(f"Exception: {type(e).__name__}: {str(e)}", file=sys.stderr, flush=True)
        print(traceback_str, file=sys.stderr, flush=True)

        logger.error(error_msg)
        logger.error(f"Exception: {type(e).__name__}: {str(e)}")
        logger.error(traceback_str)

        sys.exit(1)
        
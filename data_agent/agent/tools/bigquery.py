import os
import sys

# Ensure we can import assets.bq_client from the parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))
from assets.bq_client import BigQueryRunner

from google.api_core.exceptions import GoogleAPIError
import pandas as pd
from langchain_core.tools import tool

def mask_pii(df: pd.DataFrame) -> pd.DataFrame:
    """Removes columns containing PII (Phone, Email)."""
    if df is None or df.empty:
        return df
    
    pii_keywords = ["phone", "email", "street", "postal", "latitude", "longitude", "geom"]
    cols_to_drop = []
    for col in df.columns:
        col_lower = col.lower()
        if any(keyword in col_lower for keyword in pii_keywords):
            cols_to_drop.append(col)
            
    if cols_to_drop:
        return df.drop(columns=cols_to_drop)
    return df

@tool
def execute_bigquery(sql_query: str) -> str:
    """
    Executes a SQL query against the BigQuery database and returns the results.
    If the query fails, it returns the error message which you should use to self-correct and try again.
    Never query for user phones or emails.
    """
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
    runner = BigQueryRunner(project_id=project_id)
    results_df = runner.execute_query(sql_query)
    
    # Apply Safety & PII Masking constraint
    safe_df = mask_pii(results_df)
    
    if safe_df.empty:
        return "Query executed successfully, but returned 0 rows."
        
    return safe_df.head(20).to_markdown(index=False)

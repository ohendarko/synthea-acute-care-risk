"""Load the modelling table from Athena."""

import awswrangler as wr
import pandas as pd

from acr.athena import DATABASE, WORKGROUP


def load_model_input() -> pd.DataFrame:
    """Read model_input through the project workgroup, with Athena's column types."""
    return wr.athena.read_sql_query(
        "SELECT * FROM model_input",
        database=DATABASE,
        workgroup=WORKGROUP,
        ctas_approach=False,
    )

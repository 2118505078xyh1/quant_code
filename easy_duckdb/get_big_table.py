import duckdb
import sys
from pathlib import Path

project_path = Path(__file__).parent.parent
sys.path.append(str(project_path))
from path_all import stocks_database_path

with duckdb.connect(stocks_database_path) as con:
    table_name = "stocks_data_all"
    df = con.execute(
        f"""SELECT * FROM {table_name}
        WHERE code=('000001') ;"""
    ).fetchdf()
print(df[["date", "report_date"]].to_numpy()[-200:])

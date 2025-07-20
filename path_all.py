from pathlib import Path

p = Path(__file__)
project_code_path = p.parent
project_data_path = Path(p.parent.parent) / "data"
stocks_data_path = project_data_path / "stocks_data"
stocks_data_finance_path = project_data_path / "stocks_data_finance"
stocks_database_path = project_data_path / "quant_data.duckdb"

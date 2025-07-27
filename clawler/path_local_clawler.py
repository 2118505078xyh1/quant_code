from pathlib import Path

project_path = Path(__file__).parent.parent.parent
codes_path = Path(__file__).parent.parent
stocks_data_path = project_path / "data\\stocks_data"
stocks_data_finance_path = project_path / "data\\stocks_data_finance"
stocks_database_path = project_path / "data\\quant_data.duckdb"

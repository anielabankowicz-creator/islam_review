from pathlib import Path

from reader import create_record_id, find_input_csv, read_covidence_csv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_FOLDER = PROJECT_ROOT / "data" / "input"

input_file = find_input_csv(INPUT_FOLDER)
df = read_covidence_csv(input_file)

print(f"Input file: {input_file.name}")
print(f"Records found: {len(df)}")
print(f"First record ID: {create_record_id(df.iloc[0], 1)}")
print(f"First title: {df.iloc[0]['Title']}")
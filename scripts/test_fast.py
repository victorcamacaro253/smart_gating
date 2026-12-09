import pandas as pd
header = pd.read_csv("data/raw/flights.csv", nrows=0)
print([c for c in header.columns if "SCHEDULED" in c or "TIME" in c])
import pandas as pd

df = pd.read_csv("./NasdaqTickers.csv")

print(df.head())

output = pd.DataFrame()
output["ticker"] = df["Symbol"]
output["price"] = df["Last Sale"].map(lambda x: x.replace("$", ""))

output.to_csv("./priceTableSeed.csv", index=False)
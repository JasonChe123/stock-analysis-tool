import os
import time
import pandas as pd
import yfinance as yf


def main():
    # Read symbols from CSV
    stock_list_path = 'stock_list.csv'
    symbols = pd.read_csv(stock_list_path)['Symbol'].dropna().unique().tolist()

    # Create data directory if not exists
    os.makedirs('data', exist_ok=True)

    batch_size = 150
    for i in range(0, len(symbols), batch_size):
        batch = symbols[i:i+batch_size]
        print(f"Downloading batch {i//batch_size+1} ({len(batch)} symbols)...")
        save_batch_data(batch)
        time.sleep(60)  # 30s delay to avoid rate limits

    print("Download complete.")


def save_batch_data(batch):
    data = yf.download(
        tickers=batch,
        period="3y",
        interval="1d",
        group_by='ticker',
        auto_adjust=False,
        threads=True,
        progress=False,
    )
    # Save each symbol's data
    for symbol in batch:
        try:
            # yfinance returns a MultiIndex DataFrame for multiple tickers
            if isinstance(data.columns, pd.MultiIndex):
                df = data.xs(symbol, axis=1, level=0, drop_level=False)
            else:
                df = data
            if not df.empty:
                df.to_csv(f"data/{symbol}.csv")
        except Exception as e:
            print(f"Failed for {symbol}: {e}")


if __name__ == '__main__':
    main()
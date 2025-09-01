# Stock Analysis Tool - DeMark Sequential Signals

A Python-based stock analysis tool that downloads historical stock data and identifies DeMark Sequential buy/sell signals using weekly technical analysis.

## Overview

This project analyzes stock market data to identify DeMark Sequential signals, a technical analysis method developed by Tom DeMark. The tool:

- Downloads 3 years of daily candlestick data for stocks from a predefined list
- Resamples data to weekly intervals for DeMark Sequential analysis
- Identifies buy and sell signals based on setup and countdown phases on weekly charts
- Generates interactive charts using Plotly for signal visualization
- Processes multiple stocks concurrently for efficient analysis

## Features

- **Data Download**: Automated download of historical stock data using yfinance
- **Weekly Analysis**: Resamples daily data to weekly intervals for DeMark Sequential analysis
- **DeMark Sequential Analysis**: Implementation of DeMark's Sequential signal methodology
- **Signal Detection**: Identifies setup and countdown phases for both buy and sell signals on weekly charts
- **Interactive Charts**: Plotly-based weekly candlestick charts with signal markers
- **Multi-threading**: Concurrent processing of multiple stocks for performance
- **Volume Filtering**: Filters signals based on minimum volume requirements

## Prerequisites

- Python 3.8 or higher
- Virtual environment (recommended)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd DayTrading-Analysis
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### 1. Prepare Stock List

Ensure you have a `stock_list.csv` file with stock symbols. The file should contain a column named "Symbol" with stock tickers.

### 2. Download Data

Run the data download script to fetch historical data for all stocks:

```bash
python download_candlesticks.py
```

This will:
- Read symbols from `stock_list.csv`
- Download 3 years of daily data for each symbol
- Save data as CSV files in the `data/` directory
- Process in batches to avoid rate limits

### 3. Analyze Signals

Run the main analysis script to identify DeMark Sequential signals:

```bash
python main.py
```

Or run the signal analysis directly:

```bash
python get_demark_signal.py
```

### 4. View Results

The analysis will:
- Process all downloaded stock data and resample to weekly intervals
- Identify buy and sell signals in the last 5 weeks
- Display interactive weekly charts for stocks with recent signals
- Print summary of signals found

## DeMark Sequential Methodology

The tool implements DeMark's Sequential signal system:

### Setup Phase
- **Buy Setup**: 9 consecutive closes, each lower than the close 4 bars earlier
- **Sell Setup**: 9 consecutive closes, each higher than the close 4 bars earlier

### Countdown Phase
- **Buy Countdown**: Price closes at or below the low 2 bars earlier
- **Sell Countdown**: Price closes at or above the high 2 bars earlier

### Signal Generation
- Setup completion triggers countdown phase
- Countdown signals are generated when conditions are met
- Volume filtering ensures sufficient liquidity

## Configuration

Key parameters can be adjusted in `get_demark_signal.py`:

- `MAX_CHART_PLOTS`: Maximum number of charts to display (default: 20)
- `MIN_VOLUME`: Minimum volume filter (default: 1,000,000,000)
- `MAX_CHART_PLOTS`: Maximum charts to display

## File Structure

```
├── main.py                 # Main execution script
├── download_candlesticks.py # Data download utility
├── get_demark_signal.py    # DeMark signal analysis
├── stock_list.csv         # List of stock symbols to analyze
├── data/                  # Downloaded stock data (CSV files)
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## Dependencies

- **pandas**: Data manipulation and analysis
- **yfinance**: Yahoo Finance data download
- **plotly**: Interactive chart generation
- **tqdm**: Progress bars
- **numpy**: Numerical computations

## Notes

- Data is downloaded from Yahoo Finance and may have rate limits
- The tool processes data in batches to avoid overwhelming the API
- Daily data is resampled to weekly intervals for DeMark Sequential analysis
- Charts are displayed in your default web browser
- Ensure sufficient disk space for storing historical data

## Disclaimer

This tool is for educational and research purposes only. It should not be considered as financial advice. Always conduct your own research and consider consulting with a financial advisor before making investment decisions.

## License

[Add your license information here]

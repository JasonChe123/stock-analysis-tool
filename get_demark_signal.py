from concurrent.futures import ThreadPoolExecutor, as_completed
import os
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from tqdm import tqdm

DATA_DIR = "data"
BUY_SIGNALS = 0
SELL_SIGNALS = 0
MAX_CHART_PLOTS = 20
MIN_VOLUME = 1_000_000_000
symbols = [f[:-4] for f in os.listdir(DATA_DIR) if f.endswith(".csv")]


def resample_to_weekly(df):
    df = df.copy()
    try:
        # Make sure the index is datetime
        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)

        # Define the OHLCV aggregation rules
        ohlc_dict = {
            'Open': 'first',  # First price of the week
            'High': 'max',  # Highest price of the week
            'Low': 'min',  # Lowest price of the week
            'Close': 'last',  # Last price of the week
            'Adj Close': 'last',  # Last adjusted close of the week
            'Volume': 'sum'  # Sum of volume for the week
        }

        # Resample to weekly data
        weekly = df.resample('W', label='right', closed='right').agg(ohlc_dict)

        # Drop any weeks with missing data
        weekly = weekly.dropna()

        return weekly

    except Exception as e:
        print(f"Error in resample_to_weekly: {e}")
        return pd.DataFrame()


def demark_sequential_signals(df, direction='buy'):
    # Add volume condition
    volume_condition = (df['Volume'] * df['Adj Close']) > MIN_VOLUME

    # Setup phase
    if direction == 'buy':
        setup = (df['Close'].lt(df['Close'].shift(4)) & volume_condition).astype(int)
    else:
        setup = (df['Close'].gt(df['Close'].shift(4)) & volume_condition).astype(int)

    setup_count = setup.groupby((setup.ne(setup.shift())).cumsum()).cumsum()
    setup_completed = (setup_count.ge(9)) & (setup.eq(1))

    # Handle setup signal with proper type casting
    shifted_setup = setup_completed.shift(1).astype(bool).fillna(False)
    setup_signal = setup_completed & (~shifted_setup)

    # Create a mask for counting countdown only after setup completion
    # This will be True for all periods after a setup completion
    setup_completed_cummax = setup_signal.cummax()

    # Countdown phase
    if direction == 'buy':
        countdown = (df['Close'].le(df['Low'].shift(2)) & volume_condition).astype(int)
    else:
        countdown = (df['Close'].ge(df['High'].shift(2)) & volume_condition).astype(int)

    # Only count countdown conditions after setup completion
    countdown = countdown & setup_completed_cummax

    # Calculate rolling sums for both countdown signals
    countdown_1_count = countdown.rolling(window=4).sum()
    countdown_2_count = countdown.rolling(window=8).sum()

    # Generate countdown signals with explicit type casting
    countdown_1_completed = (countdown_1_count >= 4).astype(bool)
    countdown_2_completed = (countdown_2_count >= 8).astype(bool)

    # Handle countdown signals with proper type casting
    shifted_countdown_1 = countdown_1_completed.shift(1).astype(bool).fillna(False)
    shifted_countdown_2 = countdown_2_completed.shift(1).astype(bool).fillna(False)

    countdown_1_signal = countdown_1_completed & (~shifted_countdown_1)
    countdown_2_signal = countdown_2_completed & (~shifted_countdown_2)

    # Combine countdown signals - a signal is generated if either countdown1 or countdown2 is triggered
    countdown_signal = countdown_1_signal | countdown_2_signal

    return setup_signal, countdown_signal


def get_detailed_signals(df, direction='buy'):
    """
    Get separate signals for visualization purposes
    Returns setup and individual countdown signals
    """
    # Add volume condition
    volume_condition = (df['Volume'] * df['Adj Close']) > 1_000_000_000

    # Setup phase
    if direction == 'buy':
        setup = (df['Close'].lt(df['Close'].shift(4)) & volume_condition).astype(int)
    else:
        setup = (df['Close'].gt(df['Close'].shift(4)) & volume_condition).astype(int)

    setup_count = setup.groupby((setup.ne(setup.shift())).cumsum()).cumsum()
    setup_completed = (setup_count.ge(9)) & (setup.eq(1))

    # Handle setup signal with proper type casting
    shifted_setup = setup_completed.shift(1).astype(bool).fillna(False)
    setup_signal = setup_completed & (~shifted_setup)

    # Create a mask for counting countdown only after setup completion
    setup_completed_cummax = setup_signal.cummax()

    # Countdown phase
    if direction == 'buy':
        countdown = (df['Close'].le(df['Low'].shift(2)) & volume_condition).astype(int)
    else:
        countdown = (df['Close'].ge(df['High'].shift(2)) & volume_condition).astype(int)

    # Only count countdown conditions after setup completion
    countdown = countdown & setup_completed_cummax

    # Calculate rolling sums for both countdown signals
    countdown_1_count = countdown.rolling(window=4).sum()
    countdown_2_count = countdown.rolling(window=8).sum()

    # Generate countdown signals with explicit type casting
    countdown_1_completed = (countdown_1_count >= 4).astype(bool)
    countdown_2_completed = (countdown_2_count >= 8).astype(bool)

    # Handle countdown signals with proper type casting
    shifted_countdown_1 = countdown_1_completed.shift(1).astype(bool).fillna(False)
    shifted_countdown_2 = countdown_2_completed.shift(1).astype(bool).fillna(False)

    countdown_1_signal = countdown_1_completed & (~shifted_countdown_1)
    countdown_2_signal = countdown_2_completed & (~shifted_countdown_2)

    return setup_signal, countdown_1_signal, countdown_2_signal


def plot_signals_chart(df, symbol, buy_signals, sell_signals, max_display=10):
    """
    Plot weekly candlestick chart with DeMark signals
    """
    fig = go.Figure()

    # Add candlestick chart
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df['Open'],
        high=df['High'],
        low=df['Low'],
        close=df['Close'],
        name='Candlesticks'
    ))

    # Function to add signals
    def add_signals(signal_series, text, y_offset, color, symbol):
        signal_dates = df.index[signal_series]
        if symbol == 'triangle-down':
            offset_from = 'High'
            # y_offset = -y_offset
            text_position = 'top center'
        else:
            offset_from = 'Low'
            text_position = 'bottom center'

        if len(signal_dates) > 0:
            fig.add_trace(go.Scatter(
                x=signal_dates,
                y=df.loc[signal_dates, offset_from] - y_offset,
                mode='text+markers',
                text=[text] * len(signal_dates),
                textposition=text_position,
                marker=dict(symbol=symbol, size=10, color=color),
                name=f'{text} Signal',
                showlegend=True
            ))

    # Calculate y_offsets
    price_range = df['High'].max() - df['Low'].min()
    y_offset_buy = price_range * 0.05
    y_offset_sell = -price_range * 0.05

    # Get detailed signals for buy and sell
    buy_setup, buy_cd1, buy_cd2 = get_detailed_signals(df, 'buy')
    sell_setup, sell_cd1, sell_cd2 = get_detailed_signals(df, 'sell')

    # Add buy signals
    add_signals(buy_setup, "0", y_offset_buy, 'green', 'triangle-up')
    add_signals(buy_cd1, "1", y_offset_buy, 'green', 'triangle-up')
    add_signals(buy_cd2, "2", y_offset_buy, 'green', 'triangle-up')

    # Add sell signals
    add_signals(sell_setup, "0", y_offset_sell, 'red', 'triangle-down')
    add_signals(sell_cd1, "1", y_offset_sell, 'red', 'triangle-down')
    add_signals(sell_cd2, "2", y_offset_sell, 'red', 'triangle-down')

    # Update layout
    fig.update_layout(
        title=f'{symbol} - Weekly Candlestick Chart with DeMark Signals',
        yaxis_title='Price',
        xaxis_title='Date',
        template='plotly_white',
        height=800
    )

    return fig


def process_and_plot_signals(df, symbol):
    """
    Process signals and create visualization for a single symbol
    """
    # Get buy and sell signals using the original function (returns 2 values each)
    buy_setup, buy_cd = demark_sequential_signals(df, direction='buy')
    sell_setup, sell_cd = demark_sequential_signals(df, direction='sell')

    # Get detailed signals for printing
    buy_setup, buy_cd1, buy_cd2 = get_detailed_signals(df, 'buy')
    sell_setup, sell_cd1, sell_cd2 = get_detailed_signals(df, 'sell')

    # # Print signal information
    # print(f"\nSignals for {symbol}:")
    # if buy_setup.any() or buy_cd1.any() or buy_cd2.any():
    #     print("Buy Signals:")
    #     if buy_setup.any():
    #         dates = df.index[buy_setup].strftime('%Y-%m-%d').tolist()
    #         print(f"  Setup: {dates}")
    #     if buy_cd1.any():
    #         dates = df.index[buy_cd1].strftime('%Y-%m-%d').tolist()
    #         print(f"  Countdown 1: {dates}")
    #     if buy_cd2.any():
    #         dates = df.index[buy_cd2].strftime('%Y-%m-%d').tolist()
    #         print(f"  Countdown 2: {dates}")
    #
    # if sell_setup.any() or sell_cd1.any() or sell_cd2.any():
    #     print("Sell Signals:")
    #     if sell_setup.any():
    #         dates = df.index[sell_setup].strftime('%Y-%m-%d').tolist()
    #         print(f"  Setup: {dates}")
    #     if sell_cd1.any():
    #         dates = df.index[sell_cd1].strftime('%Y-%m-%d').tolist()
    #         print(f"  Countdown 1: {dates}")
    #     if sell_cd2.any():
    #         dates = df.index[sell_cd2].strftime('%Y-%m-%d').tolist()
    #         print(f"  Countdown 2: {dates}")

    # Create and return the chart
    return plot_signals_chart(df, symbol,
                              {'setup': buy_setup, 'cd1': buy_cd1, 'cd2': buy_cd2},
                              {'setup': sell_setup, 'cd1': sell_cd1, 'cd2': sell_cd2})


def display_charts(symbols_data, max_charts=10):
    """
    Display charts for multiple symbols
    """
    charts = []

    for symbol, df in list(symbols_data.items())[:max_charts]:
        try:
            chart = process_and_plot_signals(df, symbol)
            charts.append(chart)
        except Exception as e:
            print(f"Error processing {symbol}: {str(e)}")

    # Display all charts
    for chart in charts:
        chart.show()


def process_symbol(symbol):
    try:
        # Read csv file
        df = pd.read_csv(os.path.join(DATA_DIR, f"{symbol}.csv"), header=[0, 1, 2])

        # Format dataframe
        df.index = pd.to_datetime(df[df.columns[0]])
        df = df.drop(columns=df.columns[0])
        df.columns = df.columns.get_level_values(1)
        df.index.name = None

        # Flatten columns for easier access
        df = resample_to_weekly(df)
        if df.shape[0] < 30:
            return None, None, None, None, symbol  # Not enough data

        buy_setup, buy_countdown = demark_sequential_signals(df, direction='buy')
        sell_setup, sell_countdown = demark_sequential_signals(df, direction='sell')

        # Find signals in last 5 weeks
        df_last5 = df.tail(5)
        buy_setup_weeks = df_last5.index[buy_setup.tail(5) & buy_setup.tail(5)].tolist()
        buy_countdown_weeks = df_last5.index[buy_countdown.tail(5) & buy_countdown.tail(5)].tolist()
        sell_setup_weeks = df_last5.index[sell_setup.tail(5) & sell_setup.tail(5)].tolist()
        sell_countdown_weeks = df_last5.index[sell_countdown.tail(5) & sell_countdown.tail(5)].tolist()

        global BUY_SIGNALS, SELL_SIGNALS
        # Plot charts for buy signals
        if buy_setup_weeks or buy_countdown_weeks:
            BUY_SIGNALS += 1
            if BUY_SIGNALS <= MAX_CHART_PLOTS:
                display_charts({symbol: df})
            else:
                print(f"Too many buy signals: {BUY_SIGNALS} <{symbol}>")

        # Plot charts for sell signals
        if sell_setup_weeks or sell_countdown_weeks:
            SELL_SIGNALS += 1
            if SELL_SIGNALS <= MAX_CHART_PLOTS:
                display_charts({symbol: df})
            else:
                print(f"Too many sell signals: {SELL_SIGNALS} <{symbol}>")

        return buy_setup_weeks, buy_countdown_weeks, sell_setup_weeks, sell_countdown_weeks, symbol
    except Exception as e:
        print(f"Error processing {symbol}: {e}")

    return None, None, None, None, symbol


def main():
    buy_setup_signals = []
    buy_countdown_signals = []
    sell_setup_signals = []
    sell_countdown_signals = []

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {executor.submit(process_symbol, symbol): symbol for symbol in symbols}
        for future in tqdm(as_completed(futures), total=len(symbols), desc="Processing symbols"):
            buy_setup, buy_countdown, sell_setup, sell_countdown, symbol = future.result()
            if buy_setup and len(buy_setup) > 0:
                buy_setup_signals.append((symbol, buy_setup))
            if buy_countdown and len(buy_countdown) > 0:
                buy_countdown_signals.append((symbol, buy_countdown))
            if sell_setup and len(sell_setup) > 0:
                sell_setup_signals.append((symbol, sell_setup))
            if sell_countdown and len(sell_countdown) > 0:
                sell_countdown_signals.append((symbol, sell_countdown))

    print("\nSymbols with DeMark Sequential BUY SETUP signals in last 5 weeks:")
    for symbol, weeks in buy_setup_signals:
        print(f"{symbol}: {weeks}")

    print("\nSymbols with DeMark Sequential BUY COUNTDOWN signals in last 5 weeks:")
    for symbol, weeks in buy_countdown_signals:
        print(f"{symbol}: {weeks}")

    print("\nSymbols with DeMark Sequential SELL SETUP signals in last 5 weeks:")
    for symbol, weeks in sell_setup_signals:
        print(f"{symbol}: {weeks}")

    print("\nSymbols with DeMark Sequential SELL COUNTDOWN signals in last 5 weeks:")
    for symbol, weeks in sell_countdown_signals:
        print(f"{symbol}: {weeks}")


if __name__ == '__main__':
    main()

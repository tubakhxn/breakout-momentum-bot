import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime

# --- PARAMETERS ---
TICKER = 'AAPL'
START_DATE = '2020-01-01'
END_DATE = '2023-01-01'
LOOKBACK = 20
RSI_PERIOD = 14
MOMENTUM_TYPE = 'rsi'  # 'rsi' or 'sma_slope'
RSI_THRESHOLD = 55
SMA_SLOPE_PERIOD = 10
SMA_SLOPE_MIN = 0.05
STOP_LOSS_PCT = 0.02
TAKE_PROFIT_PCT = 0.04
CAPITAL = 10000
RISK_PCT = 0.02

# --- DATA LOADING ---
def load_data(ticker, start, end):
    df = yf.download(ticker, start=start, end=end)
    df = df[['Open', 'High', 'Low', 'Close', 'Volume']]
    return df

def calc_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calc_sma_slope(series, period=10):
    sma = series.rolling(window=period).mean()
    slope = sma.diff()
    return slope

# --- STRATEGY LOGIC ---
def generate_signals(df, lookback, momentum_type, rsi_period, rsi_threshold, sma_slope_period, sma_slope_min):
    df['rolling_high'] = df['High'].rolling(window=lookback).max().shift(1)
    df['rolling_low'] = df['Low'].rolling(window=lookback).min().shift(1)
    df['rsi'] = calc_rsi(df['Close'], rsi_period)
    df['sma_slope'] = calc_sma_slope(df['Close'], sma_slope_period)

    # Debug: print columns if error persists
    # print('Columns:', df.columns)


    # Drop rows with any NaNs and ensure index is DatetimeIndex for alignment
    df = df.dropna().reset_index(drop=True).copy()


    # Ensure all Series are aligned by index and are Series, not DataFrames

    # Ensure 1D arrays for Series
    close = pd.Series(np.ravel(df['Close'].values), index=df.index)
    rolling_high = pd.Series(np.ravel(df['rolling_high'].values), index=df.index)
    rolling_low = pd.Series(np.ravel(df['rolling_low'].values), index=df.index)

    # Align indexes explicitly
    close, rolling_high = close.align(rolling_high, join='inner')
    close, rolling_low = close.align(rolling_low, join='inner')

    df['long_signal'] = (close > rolling_high)
    df['short_signal'] = (close < rolling_low)

    if momentum_type == 'rsi':
        df['long_signal'] &= (df['rsi'] > rsi_threshold)
        df['short_signal'] &= (df['rsi'] < (100 - rsi_threshold))
    elif momentum_type == 'sma_slope':
        df['long_signal'] &= (df['sma_slope'] > sma_slope_min)
        df['short_signal'] &= (df['sma_slope'] < -sma_slope_min)
    return df

# --- BACKTESTING ---
def backtest(df, stop_loss_pct, take_profit_pct, capital, risk_pct):
    trades = []
    position = None
    entry_price = 0
    entry_time = None
    equity = [capital]
    for i in range(1, len(df)):
        row = df.iloc[i]
        prev_row = df.iloc[i-1]
        # Ensure all price fields are float scalars
        def scalar(x):
            if isinstance(x, (pd.Series, np.ndarray)):
                return float(x.item())
            return float(x)
        row_low = scalar(row['Low'])
        row_high = scalar(row['High'])
        row_close = scalar(row['Close'])
        if position is None:
            long_signal = row['long_signal']
            short_signal = row['short_signal']
            if isinstance(long_signal, (pd.Series, np.ndarray)):
                long_signal = bool(long_signal.item())
            if isinstance(short_signal, (pd.Series, np.ndarray)):
                short_signal = bool(short_signal.item())
            if long_signal:
                position = 'long'
                entry_price = row_close
                entry_time = row.name
                size = (capital * risk_pct) / (stop_loss_pct * row_close)
                stop_loss = entry_price * (1 - stop_loss_pct)
                take_profit = entry_price * (1 + take_profit_pct)
            elif short_signal:
                position = 'short'
                entry_price = row_close
                entry_time = row.name
                size = (capital * risk_pct) / (stop_loss_pct * row_close)
                stop_loss = entry_price * (1 + stop_loss_pct)
                take_profit = entry_price * (1 - take_profit_pct)
        else:
            exit = False
            exit_reason = ''
            if position == 'long':
                short_signal = row['short_signal']
                if isinstance(short_signal, (pd.Series, np.ndarray)):
                    short_signal = bool(short_signal.item())
                if row_low <= stop_loss:
                    exit = True
                    exit_price = stop_loss
                    exit_reason = 'stop_loss'
                elif row_high >= take_profit:
                    exit = True
                    exit_price = take_profit
                    exit_reason = 'take_profit'
                elif short_signal:
                    exit = True
                    exit_price = row_close
                    exit_reason = 'reverse'
            elif position == 'short':
                long_signal = row['long_signal']
                if isinstance(long_signal, (pd.Series, np.ndarray)):
                    long_signal = bool(long_signal.item())
                if row_high >= stop_loss:
                    exit = True
                    exit_price = stop_loss
                    exit_reason = 'stop_loss'
                elif row_low <= take_profit:
                    exit = True
                    exit_price = take_profit
                    exit_reason = 'take_profit'
                elif long_signal:
                    exit = True
                    exit_price = row_close
                    exit_reason = 'reverse'
            if exit:
                pnl = (exit_price - entry_price) * size if position == 'long' else (entry_price - exit_price) * size
                capital += pnl
                trades.append({
                    'entry_time': entry_time,
                    'exit_time': row.name,
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'position': position,
                    'pnl': pnl,
                    'exit_reason': exit_reason
                })
                equity = []
                current_capital = capital
                current_position = None
                current_entry_price = 0
                current_entry_time = None
                current_size = 0
                stop_loss = 0
                take_profit = 0
                for i in range(1, len(df)):
                    row = df.iloc[i]
                    prev_row = df.iloc[i-1]
                    def scalar(x):
                        if isinstance(x, (pd.Series, np.ndarray)):
                            return float(x.item())
                        return float(x)
                    row_low = scalar(row['Low'])
                    row_high = scalar(row['High'])
                    row_close = scalar(row['Close'])
                    long_signal = row['long_signal']
                    short_signal = row['short_signal']
                    if isinstance(long_signal, (pd.Series, np.ndarray)):
                        long_signal = bool(long_signal.item())
                    if isinstance(short_signal, (pd.Series, np.ndarray)):
                        short_signal = bool(short_signal.item())
                    # Check for entry
                    if current_position is None:
                        if long_signal:
                            current_position = 'long'
                            current_entry_price = row_close
                            current_entry_time = row.name
                            current_size = (current_capital * risk_pct) / (stop_loss_pct * row_close)
                            stop_loss = current_entry_price * (1 - stop_loss_pct)
                            take_profit = current_entry_price * (1 + take_profit_pct)
                        elif short_signal:
                            current_position = 'short'
                            current_entry_price = row_close
                            current_entry_time = row.name
                            current_size = (current_capital * risk_pct) / (stop_loss_pct * row_close)
                            stop_loss = current_entry_price * (1 + stop_loss_pct)
                            take_profit = current_entry_price * (1 - take_profit_pct)
                    # Check for exit
                    exit = False
                    exit_reason = ''
                    if current_position == 'long':
                        if row_low <= stop_loss:
                            exit = True
                            exit_price = stop_loss
                            exit_reason = 'stop_loss'
                        elif row_high >= take_profit:
                            exit = True
                            exit_price = take_profit
                            exit_reason = 'take_profit'
                        elif short_signal:
                            exit = True
                            exit_price = row_close
                            exit_reason = 'reverse'
                    elif current_position == 'short':
                        if row_high >= stop_loss:
                            exit = True
                            exit_price = stop_loss
                            exit_reason = 'stop_loss'
                        elif row_low <= take_profit:
                            exit = True
                            exit_price = take_profit
                            exit_reason = 'take_profit'
                        elif long_signal:
                            exit = True
                            exit_price = row_close
                            exit_reason = 'reverse'
                    # Update equity for this bar
                    if current_position == 'long':
                        unrealized = (row_close - current_entry_price) * current_size
                        equity.append(current_capital + unrealized)
                    elif current_position == 'short':
                        unrealized = (current_entry_price - row_close) * current_size
                        equity.append(current_capital + unrealized)
                    else:
                        equity.append(current_capital)
                    # If exit, update capital and record trade
                    if exit and current_position is not None:
                        pnl = (exit_price - current_entry_price) * current_size if current_position == 'long' else (current_entry_price - exit_price) * current_size
                        current_capital += pnl
                        trades.append({
                            'entry_time': current_entry_time,
                            'exit_time': row.name,
                            'entry_price': current_entry_price,
                            'exit_price': exit_price,
                            'position': current_position,
                            'pnl': pnl,
                            'exit_reason': exit_reason
                        })
                        current_position = None
                        current_entry_price = 0
                        current_entry_time = None
                        current_size = 0
                        stop_loss = 0
                        take_profit = 0
                return trades, equity

# --- METRICS ---
def compute_metrics(trades, equity):
    win_rate = sum(1 for trade in trades if trade['pnl'] > 0) / len(trades)
    profit_factor = sum(trade['pnl'] for trade in trades) / sum(-trade['pnl'] for trade in trades)
    max_drawdown = max((equity[i] - max(equity[:i])) for i in range(1, len(equity)))
    return {'win_rate': win_rate, 'profit_factor': profit_factor, 'max_drawdown': max_drawdown}

# --- PLOTTING ---
def plot_results(df, trades, equity):
    plt.figure(figsize=(14, 7))
    plt.plot(df['Close'], label='Close Price')
    plt.plot(df['rolling_high'], label='Rolling High')
    plt.plot(df['rolling_low'], label='Rolling Low')
    plt.plot(df['rsi'], label='RSI')
    plt.plot(df['sma_slope'], label='SMA Slope')
    # Convert trades to DataFrame for plotting
    if trades:
        trades_df = pd.DataFrame(trades)
        plt.scatter(trades_df['entry_time'], trades_df['entry_price'], color='green', label='Entry')
        plt.scatter(trades_df['exit_time'], trades_df['exit_price'], color='red', label='Exit')
    plt.legend()
    plt.title('Backtest Results')
    plt.show()

def main():
    df = load_data(TICKER, START_DATE, END_DATE)
    df = generate_signals(df, LOOKBACK, MOMENTUM_TYPE, RSI_PERIOD, RSI_THRESHOLD, SMA_SLOPE_PERIOD, SMA_SLOPE_MIN)
    trades, equity = backtest(df, STOP_LOSS_PCT, TAKE_PROFIT_PCT, CAPITAL, RISK_PCT)
    metrics = compute_metrics(trades, equity)
    print('Win Rate:', round(metrics['win_rate']*100, 2), '%')
    print('Profit Factor:', round(metrics['profit_factor'], 2))
    print('Max Drawdown:', round(metrics['max_drawdown']*100, 2), '%')
    plot_results(df, trades, equity)
    print('Backtest and plot complete. Close the chart window to finish.')

if __name__ == '__main__':
    main()

## dev/creator = tubakhxn

# Breakout + Momentum Trading System

This project is a Python-based backtesting framework for a breakout and momentum trading strategy. It uses historical OHLC data to detect breakout moves, applies a momentum filter (RSI or moving average slope), and simulates trades with stop-loss, take-profit, and position sizing. The system visualizes trades and equity curve, and reports key performance metrics.

## What is this project about?
- **Detects breakout trades**: Buys when price breaks above a rolling high, sells when price breaks below a rolling low.
- **Momentum filter**: Only takes trades when momentum (RSI or moving average slope) confirms the move.
- **Backtesting**: Simulates trades, tracks PnL, win rate, profit factor, and drawdown.
- **Visualization**: Plots price, breakout levels, trade entries/exits, and equity curve.
- **Parameter tuning**: Easily change lookback, stop-loss, take-profit, and momentum settings.

## How to fork and run
1. **Fork this repo** on GitHub (or download the code).
2. **Clone your fork**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/YOUR_FORK.git
   cd YOUR_FORK
   ```
3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   # or manually:
   pip install yfinance pandas numpy matplotlib
   ```
4. **Run the script**:
   ```bash
   python breakout_momentum_system.py
   ```

## Relevant links & resources
- [yfinance documentation](https://github.com/ranaroussi/yfinance)
- [pandas documentation](https://pandas.pydata.org/pandas-docs/stable/)
- [matplotlib documentation](https://matplotlib.org/stable/contents.html)
- [RSI (Investopedia)](https://www.investopedia.com/terms/r/rsi.asp)
- [Breakout trading strategies](https://www.investopedia.com/terms/b/breakout.asp)
- [Momentum trading strategies](https://www.investopedia.com/terms/m/momentum_trading.asp)

---
Feel free to modify parameters and experiment with different tickers or strategies!

import pandas as pd
import numpy as np
import os
import glob
import time
import google.genai as genai

# Constants
scale_price = 10000.0  # LOBSTER prices are multiplied by 10000

# Configure Gemini API
API_KEY = "REDACTED"
client = genai.Client(api_key=API_KEY)
MODEL_ID = 'gemini-2.5-flash'

def load_data(data_dir):
    """
    Loads LOBSTER message and orderbook files from the specified directory.
    """
    message_files = glob.glob(os.path.join(data_dir, "*message*.csv"))
    orderbook_files = glob.glob(os.path.join(data_dir, "*orderbook*.csv"))

    if not message_files or not orderbook_files:
        raise FileNotFoundError(f"No message or orderbook files found in {data_dir}")

    message_file = message_files[0]
    orderbook_file = orderbook_files[0]

    print(f"Loading message file: {message_file}")
    print(f"Loading orderbook file: {orderbook_file}")

    msg_cols = ['Time', 'Type', 'OrderID', 'Size', 'Price', 'Direction']
    messages = pd.read_csv(message_file, header=None, names=msg_cols)
    orderbook = pd.read_csv(orderbook_file, header=None)
    
    # We really only need level 1 for TWAP (mid price)
    orderbook.rename(columns={0: 'Ask_Price_1', 1: 'Ask_Size_1', 2: 'Bid_Price_1', 3: 'Bid_Size_1'}, inplace=True)

    # Scale prices to dollars
    messages['Price'] = messages['Price'] / scale_price
    orderbook['Ask_Price_1'] = orderbook['Ask_Price_1'] / scale_price
    orderbook['Bid_Price_1'] = orderbook['Bid_Price_1'] / scale_price

    return messages, orderbook

def calculate_vwap(messages):
    """
    Calculates Volume-Weighted Average Price (VWAP) for the day.
    """
    trades = messages[messages['Type'].isin([4, 5])].copy()
    if trades.empty:
        return 0.0, 0.0

    trades['DollarVolume'] = trades['Price'] * trades['Size']
    total_volume = trades['Size'].sum()
    total_dollar_volume = trades['DollarVolume'].sum()
    vwap = total_dollar_volume / total_volume
    return vwap, total_volume

def calculate_twap(messages, orderbook):
    """
    Calculates Time-Weighted Average Price (TWAP) for the day.
    """
    valid_books = orderbook[ (orderbook['Ask_Price_1'] > 0) & (orderbook['Bid_Price_1'] > 0) ].copy()
    valid_indices = valid_books.index
    times = messages.loc[valid_indices, 'Time']
    durations = times.shift(-1) - times
    mid_prices = (valid_books['Ask_Price_1'] + valid_books['Bid_Price_1']) / 2
    
    calc_df = pd.DataFrame({'MidPrice': mid_prices, 'Duration': durations})
    calc_df = calc_df.dropna()
    calc_df = calc_df[calc_df['Duration'] > 0]
    
    weighted_sum = (calc_df['MidPrice'] * calc_df['Duration']).sum()
    total_duration = calc_df['Duration'].sum()
    
    if total_duration == 0:
        return 0.0
        
    twap = weighted_sum / total_duration
    return twap

def get_gemini_action_twap(current_time, current_price, shares_held, shares_remaining, time_remaining, min_lot, max_lot, last_trade=None):
    """
    Prompts Gemini to decide how many shares to trade (0 = hold).
    Returns an integer number of shares to buy this step.
    """
    # How many shares we *should* have bought by now to be perfectly on schedule
    total_shares = shares_held + shares_remaining
    elapsed_fraction = 1.0 - (time_remaining / (time_remaining + current_time)) if (time_remaining + current_time) > 0 else 0
    shares_on_schedule = total_shares * elapsed_fraction
    shares_deficit = shares_on_schedule - shares_held  # positive = behind schedule

    if last_trade:
        secs_since = current_time - last_trade['Time']
        last_trade_str = (f"{last_trade['Quantity']} shares @ ${last_trade['Price']:.2f} "
                          f"({secs_since:.1f}s ago, at time {last_trade['Time']:.0f}s)")
    else:
        last_trade_str = "No trades executed yet."

    prompt = f"""
    You are an AI trading agent executing a TWAP (Time-Weighted Average Price) order.

    Current State:
    - Current Time: {current_time:.2f} seconds from market open
    - Current Market Price: ${current_price:.2f}
    - Total Shares to Buy: {total_shares}
    - Shares Already Bought: {shares_held}
    - Shares Remaining to Buy: {shares_remaining}
    - Time Remaining: {time_remaining:.2f} seconds

    Last Executed Trade:
    {last_trade_str}

    Constraints:
    - You can only buy 100 shares at a time
    - or you can HOLD

    Goal:
    - Spread purchases evenly over the time alloted so your average execution price tracks the market TWAP.
    - Avoid executing trades too close together — use the time since the last trade to judge pacing.

    Respond with ONLY a single integer: the number of shares to buy right now (0 to hold).
    No explanation, no units, just the integer.
    """

    

    try:
        response = client.models.generate_content(model=MODEL_ID, contents=prompt)
        text = response.text.strip()
        # Extract first integer found in the response
        import re
        match = re.search(r'\b(\d+)\b', text)
        if match:
            qty = int(match.group(1))
            # Clamp to valid range
            if qty < min_lot:
                qty = 0  # treat sub-minimum as hold
            qty = min(qty, max_lot, shares_remaining)
            return qty
        return 0  # Default: hold
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return 0

def get_gemini_action_vwap(current_time, current_price, shares_held, shares_remaining,
                           time_remaining, min_lot, max_lot,
                           volume_fraction, last_trade=None):
    """
    Prompts Gemini to decide how many shares to trade using VWAP pacing.
    volume_fraction: fraction of total day volume that has traded so far (0.0–1.0).
    Returns an integer number of shares to buy this step.
    """
    total_shares = shares_held + shares_remaining

    # VWAP schedule: we should have executed the same fraction of our order
    # as the fraction of total market volume that has already traded.
    shares_on_vwap_schedule = total_shares * volume_fraction
    vwap_deficit = shares_on_vwap_schedule - shares_held  # positive = behind schedule

    if last_trade:
        secs_since = current_time - last_trade['Time']
        last_trade_str = (
            f"{last_trade['Quantity']} shares @ ${last_trade['Price']:.2f} "
            f"({secs_since:.1f}s ago, at time {last_trade['Time']:.0f}s)"
        )
    else:
        last_trade_str = "No trades executed yet."

    prompt = f"""
    You are an AI trading agent executing a VWAP (Volume-Weighted Average Price) order.

    Current State:
    - Current Time: {current_time:.2f} seconds from market open
    - Current Market Price: ${current_price:.2f}
    - Total Shares to Buy: {total_shares}
    - Shares Already Bought: {shares_held}
    - Shares Remaining to Buy: {shares_remaining}
    - Time Remaining: {time_remaining:.2f} seconds

    VWAP Schedule (volume-based pacing):
    - Market Volume Traded So Far: {volume_fraction*100:.1f}% of total horizon volume
    - Shares You Should Have Bought By Now: {shares_on_vwap_schedule:.1f}
    - Schedule Deficit: {vwap_deficit:+.1f} shares (positive = behind, negative = ahead)

    Last Executed Trade:
    {last_trade_str}

    Constraints:
    - You can only buy 100 shares at a time
    - or you can HOLD

    Goal:
    - Pace your purchases proportionally to market volume activity, not time.
    - When market volume is high, you should be more active. When quiet, ease off.
    - If your deficit is large (you are behind the volume schedule), consider buying now.
    - If you are ahead of the volume schedule or just traded recently, HOLD.

    Respond with ONLY a single integer: the number of shares to buy right now (0 to hold).
    No explanation, no units, just the integer.
    """

    try:
        response = client.models.generate_content(model=MODEL_ID, contents=prompt)
        text = response.text.strip()
        import re
        match = re.search(r'\b(\d+)\b', text)
        if match:
            qty = int(match.group(1))
            if qty < min_lot:
                qty = 0
            qty = min(qty, max_lot, shares_remaining)
            return qty
        return 0
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return 0

def run_simulation(messages, orderbook, side, quantity, trade_size, horizon, num_steps,
                   benchmark, benchmark_name, strategy='twap'):
    """
    Simulates the trading day over the first `horizon` data points,
    calling Gemini `num_steps` times to decide how many shares to trade.

    Args:
        messages        : full message DataFrame (sliced to `horizon` rows)
        orderbook       : full orderbook DataFrame (sliced to `horizon` rows)
        side            : 'buy' or 'sell'
        quantity        : total shares to execute
        trade_size      : fixed lot size per trade
        horizon         : number of data points to use from start of day
        num_steps       : how many times Gemini is called (evenly spaced)
        benchmark       : TWAP or VWAP price used for slippage calculation
        benchmark_name  : label to print ('TWAP' or 'VWAP')
        strategy        : 'twap' or 'vwap' — selects which prompt function to use
    """
    # --- Slice to the requested horizon ---
    messages  = messages.iloc[:horizon].reset_index(drop=True)
    orderbook = orderbook.iloc[:horizon].reset_index(drop=True)

    start_time = messages['Time'].min()
    end_time   = messages['Time'].max()
    duration   = end_time - start_time
    step_size  = duration / num_steps

    # Pre-compute cumulative volume profile for VWAP strategy
    trade_mask        = messages['Type'].isin([4, 5])
    vol_series        = messages['Size'].where(trade_mask, 0)
    cumulative_volume = vol_series.cumsum()
    total_volume      = cumulative_volume.iloc[-1] if not vol_series.empty else 1

    side_up = side.upper()
    print(f"\n--- Starting {strategy.upper()} Execution Simulation ---")
    print(f"Goal: {side_up} {quantity} shares | Order size: {trade_size} | Horizon: {horizon} rows | Gemini steps: {num_steps}")
    print(f"Time Window: {start_time:.2f}s to {end_time:.2f}s ({duration:.2f}s total)")

    shares_remaining = quantity
    shares_executed  = 0
    executed_trades  = []

    current_sim_time = start_time
    current_idx      = 0

    while current_sim_time < end_time and shares_remaining > 0:
        # Advance row index to match current sim time
        while current_idx < len(messages) and messages.loc[current_idx, 'Time'] < current_sim_time:
            current_idx += 1

        if current_idx >= len(messages):
            break

        best_bid = orderbook.loc[current_idx, 'Bid_Price_1']
        best_ask = orderbook.loc[current_idx, 'Ask_Price_1']

        if best_bid <= 0 or best_ask <= 0:
            current_sim_time += step_size
            continue

        mid_price      = (best_bid + best_ask) / 2
        time_remaining = end_time - current_sim_time
        last_trade     = executed_trades[-1] if executed_trades else None

        # Dispatch to the right prompt function based on strategy
        if strategy == 'vwap':
            vol_so_far      = cumulative_volume.iloc[min(current_idx, len(messages) - 1)]
            volume_fraction = vol_so_far / total_volume if total_volume > 0 else 0
            trade_qty = get_gemini_action_vwap(
                current_sim_time, mid_price, shares_executed, shares_remaining, time_remaining,
                min_lot=trade_size, max_lot=trade_size,
                volume_fraction=volume_fraction,
                last_trade=last_trade
            )
        else:  # twap
            trade_qty = get_gemini_action_twap(
                current_sim_time, mid_price, shares_executed, shares_remaining, time_remaining,
                min_lot=trade_size, max_lot=trade_size,
                last_trade=last_trade
            )

        action_label = f"{side_up} {trade_qty}" if trade_qty > 0 else "HOLD"
        print(f"Step {current_idx:3d} | Time: {current_sim_time:.0f}s | Price: ${mid_price:.2f} "
              f"| Rem: {shares_remaining} | Action: {action_label}")

        if trade_qty > 0:
            # Buys cross the spread and lift the ask; sells hit the bid
            exec_price = best_ask if side == 'buy' else best_bid

            executed_trades.append({
                'Step'    : current_idx,
                'Time'    : current_sim_time,
                'Price'   : exec_price,
                'Quantity': trade_qty,
                'Side'    : side_up,
            })

            shares_executed  += trade_qty
            shares_remaining -= trade_qty
            print(f"   >>> EXECUTED {trade_qty} shares @ ${exec_price:.2f}")

        current_sim_time += step_size
        time.sleep(1)   # rate-limit API calls

    # --- Summary ---
    print(f"\n--- Simulation Complete ---")
    if executed_trades:
        avg_exec_price = sum(t['Price'] * t['Quantity'] for t in executed_trades) / shares_executed
        # Slippage: positive = paid more than TWAP (bad for buys), negative = received less (bad for sells)
        slippage      = avg_exec_price - benchmark
        slippage_bps  = (slippage / benchmark) * 10000
        slippage_sign = "+" if slippage >= 0 else ""
        print(f"Shares {side_up}:            {shares_executed}/{quantity}")
        print(f"Avg Execution Price:    ${avg_exec_price:.4f}")
        print(f"Benchmark {benchmark_name}:         ${benchmark:.4f}")
        print(f"Slippage:              {slippage_sign}${slippage:.4f}  ({slippage_sign}{slippage_bps:.1f} bps)")
    else:
        print("No trades executed.")

    return executed_trades

def main():
    # ── Configuration ──────────────────────────────────────────────
    SIDE       = 'buy'    # 'buy' or 'sell'
    QUANTITY   = 500      # total shares to execute
    ORDER_SIZE = 100      # lot size per trade
    HORIZON    = 10000    # number of data points (rows) to use from start of day
    NUM_STEPS  = 10       # how many times Gemini is asked (evenly spaced across the horizon)
    STRATEGY   = 'vwap'   # 'twap' or 'vwap'
    # ───────────────────────────────────────────────────────────────

    sample_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..", "Datasets", "LOBSTER_SampleFile_GOOG_2012-06-21_1"
    )

    try:
        print("Reading market data...")
        messages, orderbook = load_data(sample_dir)
        print(f"Data loaded. {len(messages)} total messages (using first {HORIZON} rows).")

        # Benchmarks computed over the horizon slice only
        msgs_slice = messages.iloc[:HORIZON]
        ob_slice   = orderbook.iloc[:HORIZON]
        real_twap  = calculate_twap(msgs_slice, ob_slice)
        real_vwap, _ = calculate_vwap(msgs_slice)
        print(f"Horizon TWAP: ${real_twap:.4f}")
        print(f"Horizon VWAP: ${real_vwap:.4f}")

        benchmark      = real_vwap if STRATEGY == 'vwap' else real_twap
        benchmark_name = 'VWAP'  if STRATEGY == 'vwap' else 'TWAP'

        run_simulation(messages, orderbook, SIDE, QUANTITY, ORDER_SIZE, HORIZON, NUM_STEPS,
                       benchmark=benchmark, benchmark_name=benchmark_name, strategy=STRATEGY)

    except Exception as e:
        print(f"An error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

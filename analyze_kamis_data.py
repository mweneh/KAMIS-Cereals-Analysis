import pandas as pd
import numpy as np

def analyze_dataset(file_path, commodity_name):
    print(f"Analyzing {commodity_name} data from {file_path}...")
    try:
        df = pd.read_excel(file_path)
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return None, None

    # Convert Date to datetime with robust error handling
    if 'Date' in df.columns:
        # Try standard conversion first, fallback to mixed/coerce
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        if df['Date'].isna().sum() > 0:
            print(f"  Warning: {df['Date'].isna().sum()} invalid dates found and coerced to NaT.")
            df = df.dropna(subset=['Date']) # Drop rows with invalid dates for analysis
    else:
        print("Error: 'Date' column not found.")
        return None, None

    # Basic stats
    num_records = len(df)
    num_markets = df['Market'].nunique()
    num_counties = df['County'].nunique()
    
    print(f"  Total Records: {num_records}")
    print(f"  Total Markets: {num_markets}")
    print(f"  Total Counties: {num_counties}")
    print(f"  Date Range: {df['Date'].min()} to {df['Date'].max()}")

    # Market consistency
    market_stats = df.groupby('Market').agg(
        record_count=('Date', 'count'),
        min_date=('Date', 'min'),
        max_date=('Date', 'max'),
        county=('County', 'first')
    ).reset_index()

    # Calculate frequency (avg days between reports)
    market_frequencies = []
    for market in df['Market'].unique():
        market_dates = df[df['Market'] == market]['Date'].sort_values()
        if len(market_dates) > 1:
            diffs = market_dates.diff().dropna().dt.days
            avg_diff = diffs.mean()
            median_diff = diffs.median()
            std_diff = diffs.std()
        else:
            avg_diff = np.nan
            median_diff = np.nan
            std_diff = np.nan
        market_frequencies.append({
            'Market': market,
            'avg_days_between': avg_diff,
            'median_days_between': median_diff,
            'std_days_between': std_diff
        })
    
    freq_df = pd.DataFrame(market_frequencies)
    market_stats = pd.merge(market_stats, freq_df, on='Market')
    
    # County consistency
    county_counts = df['County'].value_counts().reset_index()
    county_counts.columns = ['County', 'count']

    return market_stats, county_counts

# Run analysis
maize_markets, maize_counties = analyze_dataset('KAMIS DRY MAIZE Market Prices.xls', 'Dry Maize')
rice_markets, rice_counties = analyze_dataset('KAMIS RICE Market Prices.xls', 'Rice')

if maize_markets is not None and rice_markets is not None:
    # Compare Markets
    maize_market_set = set(maize_markets['Market'].str.lower().str.strip())
    rice_market_set = set(rice_markets['Market'].str.lower().str.strip())
    
    common_markets = maize_market_set.intersection(rice_market_set)
    only_maize = maize_market_set - rice_market_set
    only_rice = rice_market_set - maize_market_set
    
    print("\nComparison Summary:")
    print(f"  Common Markets: {len(common_markets)}")
    print(f"  Markets only in Maize data: {len(only_maize)}")
    print(f"  Markets only in Rice data: {len(only_rice)}")

    print("\n--- Detailed Market Analysis (Top 10 inconsistencies by low record count) ---")
    print("Maize (Bottom 10):")
    print(maize_markets.sort_values('record_count').head(10)[['Market', 'county', 'record_count', 'min_date', 'max_date', 'median_days_between']])
    
    print("\nRice (Bottom 10):")
    print(rice_markets.sort_values('record_count').head(10)[['Market', 'county', 'record_count', 'min_date', 'max_date', 'median_days_between']])

    # Save detailed reports
    maize_markets.to_csv('maize_market_consistency.csv', index=False)
    rice_markets.to_csv('rice_market_consistency.csv', index=False)
    print("\nDetailed market consistency reports saved to 'maize_market_consistency.csv' and 'rice_market_consistency.csv'")

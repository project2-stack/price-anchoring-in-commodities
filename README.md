# Do Commodity Prices Return to Their Long-Run Levels?

This repository contains a mock commodity futures portfolio that tests a single theory: when a commodity trades far below its long-run price, investors expect a recovery, and prices tend to revert. The model is deliberately simple, with one signal, one benchmark, and one hypothesis, so that every result can be traced to the theory it is designed to test.

## Theory

Investors anchor their expectations to the price levels they have observed over long periods. A commodity that trades well below its long-run level is therefore expected to recover, and one that trades well above it is expected to fall. Asness, Moskowitz, and Pedersen (2013) document this pattern as value in commodities: contracts that are cheap relative to their price five years earlier tend to outperform contracts that are expensive. Baker and Wurgler (2006) motivate the use of a sentiment measure, since prices are most likely to overshoot their long-run levels when investors are pessimistic.

## Construction

- **Universe:** WTI crude oil, natural gas, gold, copper, corn, and soybeans. The contract list is defined in `config.yaml`, so further commodities can be added without changes to the code.
- **Signal:** the logarithm of the average price over the year centred five years earlier (months t−66 to t−54) divided by the current price. A high value indicates a cheap contract. Averaging over a year keeps a single unusual month from deciding the signal. The signal at the end of each month sets the positions held in the following month.
- **Portfolio:** a long position in the three cheapest contracts and a short position in the three most expensive, with equal weights.
- **Rebalancing:** monthly.
- **Collateral:** a futures position requires only margin, so the capital behind the portfolio is held as collateral and earns the three-month Treasury bill rate. The monthly return is the Treasury bill return plus the weighted change in futures prices, less transaction costs.
- **Costs:** positions are reset to their target weights each month, and costs are charged on the change in target weights.
- **Benchmark:** an equal-weighted long position in all contracts.

## Hypothesis

- **H1:** cheap contracts outperform expensive contracts.
- **H2:** the difference is larger in the months after pessimistic sentiment.

## Sentiment index

The index is the average of the standardised University of Michigan Consumer Sentiment Index and the standardised, inverted VIX, both from FRED. A high value indicates optimism, and a low value indicates pessimism.

Each series is standardised with an expanding window, so the value of the index in any month uses only data available in that month. Both series begin in 1990, which provides a long history before the sample period. For hypothesis H2, each month is labelled as low, middle, or high sentiment by full-sample terciles, and returns in each month are compared with the sentiment label of the month before.

## Common design

- **Sample period:** January 2010 to the most recent available month. The signal requires five and a half years of prior prices. Price data begins in 2005, so the first full portfolio is formed in mid-2010.
- **Transaction costs:** 10 basis points per unit of turnover.
- **Metrics:** annual return, volatility, Sharpe ratio, maximum drawdown, and correlation with the S&P 500. Each portfolio is measured over the months in which it is held, and the number of months is reported with the results.

## Repository structure

```
price-anchoring-in-commodities/
├── config.yaml          all parameters, including the contract list
├── requirements.txt
├── data/
│   ├── raw/             downloaded data (not tracked)
│   └── processed/       cleaned data (not tracked)
├── src/
│   ├── data.py          futures prices and Treasury bill rates
│   ├── sentiment.py     sentiment index
│   ├── signals.py       five-year value signal
│   ├── backtest.py      portfolio returns
│   └── metrics.py       performance metrics and tests
├── tests/               offline tests
├── notebooks/           analysis and figures
└── reports/figures/     saved charts
```

## Data sources

- **Futures prices:** Yahoo Finance continuous contracts, through the `yfinance` package.
- **Treasury bill rate and sentiment inputs:** Federal Reserve Economic Data (FRED).
- **S&P 500:** the SPY exchange-traded fund from Yahoo Finance, used to measure the correlation of each portfolio with equities.

## Known limitations

- Continuous futures series from Yahoo Finance are not precisely adjusted for contract rolls.
- Six contracts form a small cross-section, so results for any single month depend heavily on individual commodities.
- In April 2020 the front-month WTI contract settled below zero, which requires care when logarithms of prices are taken.

## Status

Work in progress. Results will be added as the analysis is completed.

## References

- Asness, C. S., Moskowitz, T. J., and Pedersen, L. H. (2013). Value and momentum everywhere. *Journal of Finance*, 68(3), 929–985.
- Baker, M., and Wurgler, J. (2006). Investor sentiment and the cross-section of stock returns. *Journal of Finance*, 61(4), 1645–1680.

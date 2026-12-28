def signals(close):
    tomorrow = close.shift(-1)
    average = close.rolling(5, center=True).mean()
    return tomorrow > average.bfill()

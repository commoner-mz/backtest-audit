def signals(close):
    return close.shift(1) > close.shift(1).rolling(5).mean()

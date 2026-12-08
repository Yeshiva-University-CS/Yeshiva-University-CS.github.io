# Prices Manager

The prices manager will be an object that will expose one method to fetch the price of a stock given its ticker. In the constructor, the Prices Manager will subscribe to the kafka price topic and manage an in memeory hash table of the prices. When price updates are received via the price topic the hash table will be proactively updated. This lends itself to providing the client with the most up-to-date price with the lowest latency upon request. 


## API

Constructor:

```
new PricesManager(Logger logger)
```

Get the price of a stock:

```
public float getPrice(String ticker)
```
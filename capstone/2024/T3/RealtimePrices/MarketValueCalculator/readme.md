# Market Value Calculator

The Market Value Calculator (MVC) service listens for price updates and updates to client portfolios. When either of those updates are received the MVC will recalculate the affected holdings of the affected clients and publish the new information.

## docker-compose.yml
This docker-compose sets up the Market Value Calculator process for development. The following containers are started:
- kafka- a container running an instance of Kafka with three topics: PriceTopic, MarketValueTopic, and ClientHoldingsTopic.
- connect- a kafka-mongo connector container
- mongodb- a container running an instance of mongo
- mvc1- the Market Value Calculator process which subscribes to the PriceTopic and ClientHoldingsTopic and publishes to the MarketValueTopic.
- mongoseeder- a short lived container that seeds the price mongo collection with the start data and sets up the sink connector between the PriceTopic and the price table. Other database setup can be added here as well. 



## Output Schema
```
{
    clientID: string,
    ticker: string,
    quantity: integer,
    price: double,
    market value: double,
    price_last_updated: long,
    holding_last_updated: long
}
```
Example: John's portfolio contains 10 shares of APPL priced at $150/share. If the price of APPL increased to $160/share, the MVC will publish a new message to the Market Value Kafka Topic that looks like this:

```
{
    clientID: <John's client ID>,
    ticker: "APPL",
    quantity: 10,
    price: 160,
    market value: 1600,
    price_last_updated: <milliseconds since New Year GMT>,
    holding_last_updated: <milliseconds since New Year GMT>,
}
```
The kafka topic will automatically load these updates into a mongo collection called "MarketValue" where the _id is a composite of the clientID and the ticker.
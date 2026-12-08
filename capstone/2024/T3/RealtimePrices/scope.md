# Realtime Prices

## Scope

Handling the ingestion of realtime stock price updates from external sources of price updates (Yahoo Finance, etc.). These realtime updates will be available via a Kafka queue which other systems in the Trade Server application can subscribe to. The most up-to-date prices will also be made available in a mongoDB table. Historical data will also be made available in a time series database. 


## Roadmap

The core of this component is the kafka price topic which ingests price updates from an external source and provides a compacted view of the price updates. Other systems in the Trade Server application can subscribe to this price topic to receive realtime price updates.

One the price topic is in place, we will work on providing a kafka sink connector that will load price updates into a mongoDB table so that the most up-to-date prices are available to be queried.

Similarly, we will work on providing a kafka sink connector that will persist price updates in a timeseries (KDB) database.

Assuming that there is a Client Holdings table in the mongo database we will provide a kafka source connector which will transfer data from the Client Holdings table to a Client Holdings Kafka topic. 

Then we will provide a Market Value calculations process which will subscribe to the price topic as well the client holdings topic and recalculate client portfolio market value in realtime as updates come in. 

Lastly, we will provide a kafka Market Value topic where the Market value calculation process will publish updates to. This will allow clients to subscribe to this topic and receive the realtime market value of their protfolio.
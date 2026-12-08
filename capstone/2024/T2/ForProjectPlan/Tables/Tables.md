# Transaction DB

- txID (P Key)
- Client ID
- Stock ID
- Quantity
- Lock in Price
- Buy/Sell
- TimeStamp of Tx Occurence
- last updated

# Client Accounts DB

- Client ID (P key)
- Stock ID (P key)
- Total Quantity Owned
- TimeStamp of Tx occurence
- last updated


> *Notes: each client holding is its own row. cash balance is a row of ##CASH under stockID
> 
> **Each Buy Sell is a two row update
> 
> ***Client initialization is a one row update
  
# Broker Inventory DB

- Stock ID (P Key)
- Quantity Owned
- Timestamp of Tx Occurence
- last updated


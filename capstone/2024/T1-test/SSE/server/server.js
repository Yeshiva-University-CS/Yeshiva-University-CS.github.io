const express = require("express");
const bodyParser = require("body-parser");
const cors = require("cors");
const { EventEmitter } = require("events");
const net = require("net");
const { Client } = require('hazelcast-client');
const JSONStream = require("JSONStream");
const AsyncLock = require("async-lock");
const MongoClient = require("mongodb").MongoClient;

const lock = new AsyncLock();
const app = express();
const eventEmitter = new EventEmitter();

const MONGO_PORT = 27017;
const MONGO_DB_NAME = "client-portfolios";
const MONGO_COLLECTION = "market_value";
const LOCAL_HOST = "127.0.0.1";
const MONGO_CONNECTION = `mongodb://127.0.0.1:${MONGO_PORT}`;
let processedCDRSMessages = 0;
let rowsSentToClients = 0;

let clientMap;

app.use(cors());
app.use(bodyParser.json());
app.use(bodyParser.urlencoded({ extended: false }));

const HTTP_PORT = parseInt(process.argv[2]);
const TCP_PORT = HTTP_PORT + 2;

const PORTFOLIOS = connectToMongoCollection();

async function connectToHazelCast() {
  const hz = await Client.newHazelcastClient();
  clientMap = await hz.getMap('clients');
}

//startServer(); // Call the async function to start the server

// Configure a TCP server to listen for CDRS connections
const tcpServer = net.createServer({ keepAlive: true }, (socket) => {
  socket.on("connection", () => {
    console.log(`Connected to CDRS node: ${socket.address}`);
  });

  // Parse each JSON object independently
  const parser = socket.pipe(JSONStream.parse());

  parser.on("data", (data) => {
    try {
      handleEvent(data);
      processedCDRSMessages++;
    } catch (error) {
      console.error("Failed to parse DataMessage from JSON:", error);
    }
  });

  socket.on("close", () => {
    console.log("Disconnected from CDRS node");
  });

  socket.on("error", (err) => {
    console.error("Error occurred:", err);
  });
});

// Once connected to HazelCast, begin listening for updates
connectToHazelCast().then(() => {
  tcpServer.listen(TCP_PORT, LOCAL_HOST, () => {
    console.log(`TCP server listening on ${LOCAL_HOST}:${TCP_PORT}`);
  });
}).catch((error) => {
  console.err('Error:', error);
});

app.get("/blotter/:clientId", (req, res) => {
  const clientId = req.params.clientId;
  console.log(`Client ${clientId} connected`);
  res.setHeader("Content-Type", "text/event-stream");
  res.setHeader("Connection", "keep-alive");
  res.setHeader("Cache-Control", "no-cache");
  res.writeHead(200);
  let processedHistoricalData = false;
  const sentTickersSet = new Set();

  clientMap.put(clientId, `http://${LOCAL_HOST}:${HTTP_PORT}`);

  // Subscribe to updates for the specific client
  const eventListener = (data) => {
    if (!processedHistoricalData) {
      lock.acquire(data.clientId + data.ticker, () => {
        sentTickersSet.add(data.clientId + data.ticker);
        sendEvent(res, data);
      });
    } else {
      sendEvent(res, data);
    }
    rowsSentToClients++;
  };
  eventEmitter.on(clientId, eventListener);

  retrievePortfolioFromMongo(clientId).then((portfolio) => {
    portfolio.forEach((row) => {
      lock.acquire(row.clientId + row.ticker, () => {
        if (!sentTickersSet.has(row.clientId + row.ticker)) {
          sendEvent(res, row);
        }
      });
    });
    processedHistoricalData = true;
    console.log("Completed portfolio retrieval");
  }).catch(error => {
    console.error("Portfolio retrieval from Mongo failed: ", error);
  });

  req.on("close", () => {
    eventEmitter.removeListener(clientId, eventListener);
    res.end();
  });
});

app.listen(HTTP_PORT, () => {
  console.log(`HTTP Server is running on http://localhost:${HTTP_PORT}`);
});


function connectToMongoCollection() {
  const client = new MongoClient(MONGO_CONNECTION);
  client.connect();
  const db = client.db(MONGO_DB_NAME);
  return db.collection(MONGO_COLLECTION);
}

async function retrievePortfolioFromMongo(clientId) {
  const query = { clientId: clientId };
  const options = {
    projection: { _id: 0, clientId: 1, ticker: 1, quantity: 1, price: 1, marketValue: 1 },
  };
  const portfolio = PORTFOLIOS.find(query, options).toArray();
  return portfolio;
}

async function handleEvent(data) {
  eventEmitter.emit(data.clientId, data);
}

async function sendEvent(res, dataMessageObj) {
  res.write(`data: ${JSON.stringify(dataMessageObj)}\n\n`);
}

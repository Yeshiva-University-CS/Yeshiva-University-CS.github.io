const express = require('express');
const { Client } = require('hazelcast-client');
const cors = require('cors');

const app = express();

const localUrl = 'localhost';
const PORT = parseInt(process.argv[2]);
const servers = [`http://${localUrl}:8010`]; //, `http://${localUrl}:8020`, `http://${localUrl}:8030`];
let currentServerIndex = -1;
let clientMap;

app.use(cors());

// Define an asynchronous function to initialize Hazelcast and start the server
async function connectToHazelCast() {
    
    const hz = await Client.newHazelcastClient();
    clientMap = await hz.getMap('clients');
}

// Route requests based on client-server mapping
app.get('/:clientId', async (req, res) => {
    const { clientId } = req.params;
    if (!clientId) {
        res.status(400).send('Client ID header missing');
        return;
    }

    let server = await clientMap.get(clientId);
    if (!server) { // roundrobin
        server = getNextServer();
    }

    res.json(server);
});

// Error handling middleware
app.use((err, req, res, next) => {
    console.error(err.stack);
    res.status(500).send('Something broke! :(');
});

// Create HTTP server
app.listen(PORT, () => {
    console.log(`API Gateway running on port ${PORT}`);
});

function getNextServer() {
    currentServerIndex = currentServerIndex >= servers.length-1 ? 0 : currentServerIndex+1;
    return servers[currentServerIndex];
}

// Call the asynchronous function to start the server
connectToHazelCast().catch(err => {
    console.error('Error connecting to HazelCast:', err);
    process.exit(1); // Exit with error status
});

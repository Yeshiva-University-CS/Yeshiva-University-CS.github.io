"# T1-test" 

Steps to start up system:
1. Navigate to 'HazelCast' and run `mvn compile exec:java -Dexec.mainClass="edu.yu.cs.capstone.ClientServerMap"` per member of the cluster.
2. Navigate to 'Gateway' and run `node gateway.js <port_num>` per gateway instance.
3. Navigate to 'SSE/server'  and run `node server.js <server_http_port>`.
    - The current Gateway impl assumes that a BlotterService node is running on port 8010
4. Navigate to 'SSE/client'  and run `npx serve`, per client.
5. Navigate to 'SSE/updater' and run `py updater.py <server_http_port> <clientId>`.
    - The first argument passed should be the same port number passed when running the BlotterService server
    - The second argument passed should be the clientId that one will use when signing into the client.
    - The current script assumes that the value passed to the server is 8000.
6. When testing for the first time, navigate to 'SSE/mongoLocal' and run `mongosh --file populatePortfolios.js`.
    - This script populates the database with the portfolios of clients with clientIds between 0 and 19 (inclusive).
7. Go to the website where the client is running and enter the clientId that was entered in the updater.

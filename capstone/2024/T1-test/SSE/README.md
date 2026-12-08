How to use:
- Make sure all imports are downloaded
- Navigate to the 'server' directory and run "node server.js <http_port>"
- Navigate to the 'client' directory and run "npx serve", per client
- Navigate to the 'updater' directory and run "py updater.py <clientId>"
    - The argument passed should be the clientId that one will use when signing into the client
    - The current script assumes that the value passed to the server is 8000
- When testing for the first time, navigate to the 'mongoLocal' directory and run "mongosh --file populatePortfolios.js"
    - This script populates the database with the portfolios of clients with clientIds between 0 and 19 (inclusive)

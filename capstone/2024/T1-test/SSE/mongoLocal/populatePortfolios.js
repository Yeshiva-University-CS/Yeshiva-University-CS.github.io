db = connect("mongodb://localhost/client-portfolios");

const entries = [];
let counter = 0;
for (let i = 0; i < 30; i++) {
  for (let x = 0; x < 20; x++) {
    const price = 2.5;
    entries[counter] = {
      clientId: "" + i,
      ticker: "tick" + x,
      quantity: x,
      price: x + price,
      marketValue: x * (x + price),
    };
    counter += 1;
  }
}

db.market_value.insertMany(entries);

printjson(db.market_value.find({ clientId: "2" }));

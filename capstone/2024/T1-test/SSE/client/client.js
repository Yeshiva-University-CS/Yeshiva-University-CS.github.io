function openBlotter(url, clientId) {
  const eventSource = new EventSource(`${url}/blotter/${clientId}`);
  eventSource.onmessage = (event) => {
    const row = JSON.parse(event.data);
    updateStockTable(row);
  };

  // Error handling for SSE connection
  eventSource.onerror = () => {
    console.error("SSE connection failed, trying to connect to another blotter.");
    eventSource.close();
    connectToBlotter(clientId);
  };
}

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("clientIdForm");
  if (form == null) {
    return;
  }
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const clientId = document.getElementById("clientId").value;
    window.location.href = `/portfolio?clientId=${clientId}`;
  });
});

document.addEventListener("DOMContentLoaded", () => {
  const clientId = new URLSearchParams(window.location.search).get("clientId");
  console.log(`ClientId: ${clientId}`);
  if (clientId != null) {
    const table = document.getElementById("stock-data");
    table.innerHTML = "";
    connectToBlotter(clientId);
  }
});

//Retrieves blotter service node address and then opens blotter
function connectToBlotter(clientId){
  fetch(`http://localhost:8000/${clientId}`) // TODO - this will be a request to HA Proxy (!!)
    .then(response => {
      if (!response.ok) {
        throw new Error(`HTTP error!\n${response.text}`);
      }
      return response.json();
    })
    .then(blotterUrl => {
      openBlotter(blotterUrl, clientId);
    })
    .catch(error => {
      console.error('Error:', error.message);
    });
}

function updateStockTable(data) {
  const rowToUpdate = document.getElementById(data.ticker);

  if (rowToUpdate) {
    rowToUpdate.cells[1].textContent = data.quantity;
    rowToUpdate.cells[2].textContent = data.price;
    rowToUpdate.cells[3].textContent = data.marketValue;
  } else {
    // If the row doesn't exist, create a new row
    const table = document.getElementById("stock-data");
    const newRow = document.createElement("tr");
    newRow.id = data. ticker;

    // Add cells for stock, quantity, price, and market value
    newRow.innerHTML = `<td>${data.ticker}</td><td>${data.quantity}</td><td>${data.price}</td><td>${data.marketValue}</td>`;
    table.appendChild(newRow);
  }
}

const http = require("node:http");

const server = http.createServer((req, res) => {
  console.log("Request received");

  setTimeout(() => {
    res.writeHead(200, {
      "Content-Type": "application/json",
    });

    res.end(
      JSON.stringify({
        service: "Slow Backend",
        message: "Response after 10 seconds",
      }),
    );
  }, 10000);
});

server.listen(9003, "127.0.0.1", () => {
  console.log("Slow Backend running on port 9003");
});

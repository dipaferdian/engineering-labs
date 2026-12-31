const http = require("node:http");

const server = http.createServer((req, res) => {
  console.log("Request received");

  setTimeout(() => {
    res.end("Request completed\n");
  }, 10000);
});

server.listen(3000, () => {
  console.log(`PID: ${process.pid}`);
  console.log("Server listening on port 3000");
});

process.on("SIGTERM", () => {
  console.log("SIGTERM received");

  server.close(() => {
    console.log("Graceful shutdown completed");
    process.exit(0);
  });
});

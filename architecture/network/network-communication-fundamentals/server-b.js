const http = require("node:http");

const server = http.createServer((req, res) => {
  res.end("Hello World");
});

server.listen(3000, "192.168.8.229", () => {
  console.log(`PID: ${process.pid}`);
  console.log("Server listening on port 3000 and ip 192.168.8.229");
});

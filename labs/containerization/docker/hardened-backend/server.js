const http = require("node:http");

const server = http.createServer((req, res) => {
  res.writeHead(200, {
    "Content-Type": "application/json",
  });

  res.end(
    JSON.stringify({
      message: "Hardened backend is running",
      pid: process.pid,
      uid: process.getuid(),
      gid: process.getgid(),
    }),
  );
});

server.listen(3000, "0.0.0.0", () => {
  console.log("Server running on port 3000");
});

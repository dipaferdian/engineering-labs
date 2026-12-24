const http = require("node:http");

let counter = 0;

http
  .createServer(async (req, res) => {
    let body = "";

    for await (const chunk of req) {
      body += chunk;
    }

    switch (req.method) {
      case "GET":
        break;

      case "PUT":
        counter = Number(body);
        break;

      case "POST":
        counter += Number(body);
        break;

      default:
        res.writeHead(405, {
          Allow: "GET, PUT, POST",
        });
        return res.end();
    }

    res.setHeader("Content-Type", "application/json");
    res.end(JSON.stringify({ counter }));
  })
  .listen(3000);

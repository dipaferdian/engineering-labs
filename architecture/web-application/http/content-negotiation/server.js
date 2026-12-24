const http = require("node:http");

const user = {
  id: 1,
  name: "Budi",
};

http
  .createServer((req, res) => {
    const accept = req.headers.accept || "*/*";

    res.setHeader("Vary", "Accept");

    switch (accept) {
      case "application/json":
      case "*/*":
        res.setHeader("Content-Type", "application/json");
        res.end(JSON.stringify(user));
        break;

      case "text/html":
        res.setHeader("Content-Type", "text/html");
        res.end(`<h1>${user.name}</h1>`);
        break;

      case "application/xml":
        res.setHeader("Content-Type", "application/xml");
        res.end(`<user><name>${user.name}</name></user>`);
        break;

      default:
        res.statusCode = 406;
        res.end();
    }
  })
  .listen(3000, "127.0.0.1");

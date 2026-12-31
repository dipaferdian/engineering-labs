const http = require("node:http");

function parseBody(contentType, body) {
  const mediaType = contentType?.split(";")[0].trim().toLowerCase();

  switch (mediaType) {
    case "application/json":
      return JSON.parse(body.toString("utf8"));

    case "application/x-www-form-urlencoded":
      return Object.fromEntries(new URLSearchParams(body.toString("utf8")));

    case "text/plain":
      return body.toString("utf8");

    default:
      return body;
  }
}

const server = http.createServer(async (req, res) => {
  console.log("Content-Type:", req.headers["content-type"]);

  const chunks = [];

  for await (const chunk of req) {
    console.log("Chunk:", chunk);
    chunks.push(chunk);
  }

  const body = Buffer.concat(chunks);

  const parsedBody = parseBody(req.headers["content-type"], body);

  console.log("Parsed body:", parsedBody);

  console.log("Raw body:", body);
  console.log("Decoded body:", body.toString("utf8"));
  console.log("Data type:", typeof body.toString("utf8"));

  res.end("OK\n");
});

server.listen(3000);

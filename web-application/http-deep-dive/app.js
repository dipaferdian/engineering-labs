const http = require("node:http");

const HOST = "127.0.0.1";
const PORT = 9400;
const MAX_BODY_SIZE = 64 * 1024;

const server = http.createServer(async (req, res) => {
  const chunks = [];
  let receivedBytes = 0;

  try {
    const url = new URL(req.url, "http://localhost");

    for await (const chunk of req) {
      receivedBytes += chunk.length;

      if (receivedBytes > MAX_BODY_SIZE) {
        res.writeHead(413, {
          Connection: "close",
        });

        res.end("Content Too Large");
        return;
      }

      chunks.push(chunk);
    }

    const body = Buffer.concat(chunks);
    const bodyText = body.toString("utf8");

    let parsedJson = null;
    let jsonParseError = null;

    const contentType = req.headers["content-type"] || "";

    if (contentType.split(";")[0].trim().toLowerCase() === "application/json") {
      try {
        parsedJson = JSON.parse(bodyText);
      } catch (error) {
        jsonParseError = error.message;
      }
    }

    const data = {
      request: {
        method: req.method,
        target: req.url,
        httpVersion: req.httpVersion,
        pathname: url.pathname,
        query: [...url.searchParams.entries()],
      },

      headers: req.headers,

      rawHeaders: req.rawHeaders,

      body: {
        length: body.length,
        text: bodyText,
        parsedJson,
        jsonParseError,
      },

      socket: {
        remoteAddress: req.socket.remoteAddress,
        remotePort: req.socket.remotePort,
        localAddress: req.socket.localAddress,
        localPort: req.socket.localPort,
      },

      process: {
        pid: process.pid,
      },
    };

    console.log(JSON.stringify(data, null, 2));

    res.writeHead(200, {
      "Content-Type": "application/json",
      "Cache-Control": "no-store",
    });

    res.end(JSON.stringify(data, null, 2));
  } catch (error) {
    if (!res.headersSent && !res.destroyed) {
      res.writeHead(400, {
        "Content-Type": "text/plain",
      });

      res.end("Bad Request");
    }

    console.error(error.message);
  }
});

server.listen(PORT, HOST, () => {
  console.log(`Listening on http://${HOST}:${PORT}`);
});

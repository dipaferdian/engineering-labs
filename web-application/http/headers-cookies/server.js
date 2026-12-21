import http from "node:http";
import { randomUUID } from "node:crypto";

const sessions = new Map();

const server = http.createServer((req, res) => {
  const cookies = Object.fromEntries(
    (req.headers.cookie ?? "")
      .split(";")
      .map((part) => part.trim())
      .filter((part) => part.includes("="))
      .map((part) => [
        part.slice(0, part.indexOf("=")),
        part.slice(part.indexOf("=") + 1),
      ]),
  );

  let sid = cookies.sid;

  // Create a session if none is recognized.
  if (!sid || !sessions.has(sid)) {
    sid = randomUUID();

    sessions.set(sid, {
      visits: 0,
    });

    res.setHeader("Set-Cookie", `sid=${sid}; Path=/; HttpOnly; SameSite=Lax`);
  }

  const session = sessions.get(sid);

  session.visits++;

  res.setHeader("Content-Type", "application/json; charset=utf-8");

  res.setHeader("Cache-Control", "no-store");

  res.end(
    JSON.stringify({
      visits: session.visits,
      receivedCookie: Boolean(cookies.sid),
      pid: process.pid,
    }),
  );
});

server.listen(Number(process.env.PORT ?? 8089), "127.0.0.1");

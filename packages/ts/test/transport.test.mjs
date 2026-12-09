import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { readFile } from "node:fs/promises";
import http from "node:http";
import https from "node:https";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import test from "node:test";
import { brotliCompressSync, deflateSync, gzipSync } from "node:zlib";
import { DialFailure, requestPeer } from "../dist/esm/transport.js";

const peer = "127.0.0.1";
const { version } = JSON.parse(await readFile(new URL("../package.json", import.meta.url)));
const signal = () => AbortSignal.timeout(5000);
const cert = fileURLToPath(new URL("./certs/loopback.crt", import.meta.url));
const key = fileURLToPath(new URL("./certs/loopback.key.pem", import.meta.url));

async function start(server) {
  await new Promise((resolve, reject) => server.once("error", reject).listen(0, peer, resolve));
  return server.address().port;
}

async function stop(server) {
  return new Promise((resolve) => {
    server.close(resolve);
    server.closeAllConnections();
  });
}

test("each pinned HTTP hop sends exactly five owned headers", async () => {
  const seen = [];
  const end = http.createServer((req, res) => {
    seen.push(req.rawHeaders);
    res.end("done");
  });
  const endPort = await start(end);
  const first = http.createServer((req, res) => {
    seen.push(req.rawHeaders);
    res.writeHead(302, { Location: `http://second.example:${endPort}/end`, "Set-Cookie": "token=test" });
    res.end();
  });
  const port = await start(first);
  try {
    const firstUrl = new URL(`http://first.example:${port}/`);
    const hop = await requestPeer(firstUrl, peer, "GET", 100, signal());
    const secondUrl = new URL(hop.location);
    const { response } = await requestPeer(secondUrl, peer, "GET", 100, signal());
    assert.equal(await response.text(), "done");
    for (const [i, target] of [firstUrl, secondUrl].entries()) {
      const raw = seen[i];
      assert.equal(raw.length, 10);
      const observed = Object.fromEntries(Array.from({ length: 5 }, (_, k) => [raw[k*2].toLowerCase(), raw[k*2+1]]));
      assert.deepEqual(observed, {host: target.host, "user-agent": `safe-fetch-guard/${version}`,
        accept: "*/*", "accept-encoding": "gzip, deflate, br", connection: "close"});
    }
  } finally {
    await Promise.all([stop(first), stop(end)]);
  }
});

for (const [coding, encode] of Object.entries({ identity: b => b, gzip: gzipSync, deflate: deflateSync, br: brotliCompressSync })) {
  test(`${coding}: decoded cap, exact boundary and response headers`, async () => {
    const body = encode(Buffer.alloc(512, 65));
    const server = http.createServer((_req, res) => {
      res.writeHead(200, {"content-encoding": coding, "content-length": body.length,
        connection: "close, x-test", "x-test": "private"});
      res.end(body);
    });
    const port = await start(server);
    try {
      const url = new URL(`http://fixture.example:${port}/`);
      const { response } = await requestPeer(url, peer, "GET", 512, signal());
      assert.equal((await response.text()).length, 512);
      assert.equal(response.headers.has("x-test"), false);
      if (coding !== "identity") {
        assert.equal(response.headers.has("content-encoding"), false);
        assert.equal(response.headers.has("content-length"), false);
      }
      await assert.rejects(requestPeer(url, peer, "GET", 511, signal()), {code:"RESPONSE_LIMIT"});
    } finally { await stop(server); }
  });
}

test("TCP refusal is eligible for fallback", async () => {
  const server = http.createServer();
  const port = await start(server);
  await stop(server);
  await assert.rejects(requestPeer(new URL(`http://fixture.example:${port}`), peer, "GET", 100, signal()), DialFailure);
});

test("aborting while buffering a response closes the pinned connection", async () => {
  let received;
  const requestStarted = new Promise((resolve) => { received = resolve; });
  let socketClosed;
  const connectionClosed = new Promise((resolve) => { socketClosed = resolve; });
  const server = http.createServer((_req, res) => {
    res.writeHead(200);
    res.write("partial");
    received();
  });
  server.once("connection", (socket) => socket.once("close", socketClosed));
  const port = await start(server);
  const controller = new AbortController();
  try {
    const pending = requestPeer(new URL(`http://fixture.example:${port}`), peer, "GET", 100, controller.signal);
    await requestStarted;
    controller.abort();
    await assert.rejects(pending, {code:"ABORTED"});
    await connectionClosed;
  } finally { await stop(server); }
});

test("truncated compressed responses fail as protocol errors", async () => {
  const compressed = gzipSync(Buffer.alloc(256, 65)).subarray(0, -4);
  const server = http.createServer((_req, res) => {
    res.writeHead(200, {"content-encoding":"gzip"});
    res.end(compressed);
  });
  const port = await start(server);
  try {
    await assert.rejects(
      requestPeer(new URL(`http://fixture.example:${port}`), peer, "GET", 512, signal()),
      {code:"RESPONSE_PROTOCOL"},
    );
  } finally { await stop(server); }
});

test("TLS pins the peer while authenticating DNS names and IP SANs; only DNS sends SNI", async () => {
  const names = [];
  const server = https.createServer({ cert: await readFile(cert), key: await readFile(key) }, (req, res) => {
    names.push(req.socket.servername);
    res.end("ok");
  });
  const port = await start(server);
  try {
    const moduleUrl = new URL("../dist/esm/transport.js", import.meta.url).href;
    const script = `import assert from 'node:assert/strict';
      import { requestPeer } from ${JSON.stringify(moduleUrl)};
      const send = host => requestPeer(new URL('https://'+host+':'+process.argv[1]), '127.0.0.1','GET',128,AbortSignal.timeout(5000));
      for(const host of ['fixture.example','127.0.0.1']) assert.equal(await (await send(host)).response.text(),'ok');
      await assert.rejects(send('other.example'), {code:'TLS'});`;
    await promisify(execFile)(process.execPath, ["--input-type=module", "-e", script, String(port)],
      {env: {...process.env, NODE_EXTRA_CA_CERTS: cert}});
    assert.deepEqual(names, ["fixture.example", false]);
  } finally { await stop(server); }
});

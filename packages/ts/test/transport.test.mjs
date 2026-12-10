import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { readFile } from "node:fs/promises";
import http from "node:http";
import https from "node:https";
import net from "node:net";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import test from "node:test";
import { brotliCompressSync, deflateSync, gzipSync } from "node:zlib";
import { DialFailure, requestPeer } from "../dist/esm/transport.js";
import { SafeFetchError } from "../dist/esm/errors.js";
import { runFetch } from "../dist/esm/fetch.js";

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
    seen.push({headers:req.rawHeaders, peer:req.socket.remoteAddress});
    res.end("done");
  });
  const endPort = await start(end);
  const first = http.createServer((req, res) => {
    seen.push({headers:req.rawHeaders, peer:req.socket.remoteAddress});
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
      const {headers:raw, peer:connectedPeer} = seen[i];
      assert.equal(connectedPeer,peer);
      assert.equal(raw.length, 10);
      const observed = Object.fromEntries(Array.from({ length: 5 }, (_, k) => [raw[k*2].toLowerCase(), raw[k*2+1]]));
      assert.deepEqual(observed, {host: target.host, "user-agent": `safe-fetch-guard/${version}`,
        accept: "*/*", "accept-encoding": "gzip, deflate, br", connection: "close"});
      assert.equal(["authorization","cookie","proxy-authorization"].some(name => name in observed), false);
    }
  } finally {
    await Promise.all([stop(first), stop(end)]);
  }
});

test("runFetch does not forward response credentials across origins", async () => {
  const seen = [];
  const second = http.createServer((req, res) => {
    seen.push(req.rawHeaders);
    res.end("done");
  });
  const secondPort = await start(second);
  const first = http.createServer((_req, res) => {
    res.writeHead(302, {
      Location: `http://other.example:${secondPort}/end`,
      "Set-Cookie": "session=private",
    });
    res.end();
  });
  const firstPort = await start(first);
  const names = [];
  const requests = [];
  try {
    const response = await runFetch(`http://first.example:${firstPort}/`, {
      maxRedirects: 1,
      policy: {allowedPorts: {http: [firstPort, secondPort]}},
    }, {
      lookup: async name => {
        names.push(name);
        return [{address: "8.8.8.8", family: 4}];
      },
      request: (url, approvedPeer, method, maximum, requestSignal) => {
        requests.push({href: url.href, peer: approvedPeer});
        assert.equal(approvedPeer, "8.8.8.8");
        return requestPeer(url, peer, method, maximum, requestSignal);
      },
    });
    assert.equal(await response.text(), "done");
    assert.deepEqual(names, ["first.example.", "other.example."]);
    assert.deepEqual(requests, [
      {href: `http://first.example:${firstPort}/`, peer: "8.8.8.8"},
      {href: `http://other.example:${secondPort}/end`, peer: "8.8.8.8"},
    ]);

    const raw = seen[0];
    assert.equal(raw.length, 10);
    const observed = Object.fromEntries(
      Array.from({length: 5}, (_, i) => [raw[i * 2].toLowerCase(), raw[i * 2 + 1]]),
    );
    assert.deepEqual(observed, {
      host: `other.example:${secondPort}`,
      "user-agent": `safe-fetch-guard/${version}`,
      accept: "*/*",
      "accept-encoding": "gzip, deflate, br",
      connection: "close",
    });
    assert.equal(
      ["authorization", "cookie", "proxy-authorization"].some(name => name in observed),
      false,
    );
  } finally {
    await Promise.all([stop(first), stop(second)]);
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
      assert.equal(response.headers.has("content-length"), false);
      if (coding !== "identity") {
        assert.equal(response.headers.has("content-encoding"), false);
      }
      await assert.rejects(requestPeer(url, peer, "GET", 511, signal()), {code:"RESPONSE_LIMIT"});
    } finally { await stop(server); }
  });
}

for (const [coding, encode] of Object.entries({ gzip: gzipSync, deflate: deflateSync, br: brotliCompressSync })) {
  test(`${coding}: high-ratio decompression is stopped at the decoded-byte limit`, async () => {
    const body = encode(Buffer.alloc(1024 * 1024, 65));
    assert.ok(body.length < 2048);
    const server = http.createServer((_req, res) => {
      res.writeHead(200, {"content-encoding":coding});
      res.end(body);
    });
    const port = await start(server);
    try {
      await assert.rejects(
        requestPeer(new URL(`http://fixture.example:${port}/`),peer,"GET",512,signal()),
        {code:"RESPONSE_LIMIT"},
      );
    } finally { await stop(server); }
  });
}

test("TCP refusal is eligible for fallback", async () => {
  const server = http.createServer();
  const port = await start(server);
  await stop(server);
  await assert.rejects(requestPeer(new URL(`http://fixture.example:${port}`), peer, "GET", 100, signal()), DialFailure);
});

test("unknown request errors are not eligible for fallback", async () => {
  const script = `
    import assert from 'node:assert/strict'
    import {EventEmitter} from 'node:events'
    import {createRequire, syncBuiltinESMExports} from 'node:module'
    const require = createRequire(import.meta.url)
    const http = require('node:http')
    let nextError
    http.request = () => {
      const request = new EventEmitter()
      request.end = () => queueMicrotask(() => request.emit('error', nextError))
      request.destroy = () => {}
      return request
    }
    syncBuiltinESMExports()
    const {DialFailure, requestPeer} = await import('./dist/esm/transport.js')
    for (const error of [new Error('synthetic'), Object.assign(new Error('synthetic'), {code: 7})]) {
      nextError = error
      await assert.rejects(
        requestPeer(new URL('http://fixture.example/'), '8.8.8.8', 'GET', 100, new AbortController().signal),
        failure => failure.code === 'CONNECTION' && !(failure instanceof DialFailure),
      )
    }
  `
  await promisify(execFile)(process.execPath, ["--input-type=module", "-e", script], {
    cwd: fileURLToPath(new URL("..", import.meta.url)),
  });
});

test("invalid pinned peers and synchronous request setup failures are rejected", async () => {
  for (const address of ["not-an-ip","fe80::1%25eth0"]) {
    await assert.rejects(
      requestPeer(new URL("http://fixture.example/"),address,"GET",128,signal()),
      {code:"CONNECTION"},
    );
  }
  await assert.rejects(
    requestPeer(new URL("http://fixture.example/"),peer,"BAD METHOD",128,signal()),
    {code:"CONNECTION"},
  );
});

test("a pre-aborted peer request does not connect", async () => {
  const controller = new AbortController();
  controller.abort();
  await assert.rejects(
    requestPeer(new URL("http://fixture.example/"),peer,"GET",128,controller.signal),
    {code:"ABORTED"},
  );
});

test("an abort racing listener registration is observed before dialing", async () => {
  const controller = new AbortController();
  const signal = controller.signal;
  const addListener = signal.addEventListener.bind(signal);
  signal.addEventListener = (type,listener,options) => {
    controller.abort();
    return addListener(type,listener,options);
  };
  await assert.rejects(
    requestPeer(new URL("http://fixture.example/"),peer,"GET",128,signal),
    {code:"ABORTED"},
  );
});

test("protocol upgrades are rejected and the upgraded socket is closed", async () => {
  let socketClosed;
  const closed = new Promise(resolve => { socketClosed = resolve; });
  const server = net.createServer(socket => {
    socket.once("data",() => socket.end(
      "HTTP/1.1 101 Switching Protocols\r\nConnection: Upgrade\r\nUpgrade: raw\r\n\r\n",
    ));
    socket.once("close",socketClosed);
  });
  const port = await start(server);
  try {
    await assert.rejects(
      requestPeer(new URL(`http://fixture.example:${port}/`),peer,"GET",128,signal()),
      {code:"RESPONSE_PROTOCOL"},
    );
    await closed;
  } finally { await new Promise(resolve => server.close(resolve)); }
});

test("response header filtering handles repeated fields and empty connection tokens", async () => {
  const server = http.createServer((_req,res) => {
    res.writeHead(200,{
      connection:"close, x-private,, keep-alive",
      "x-private":"not forwarded",
      "x-repeated":["first","second"],
    });
    res.end("ok");
  });
  const port = await start(server);
  try {
    const {response} = await requestPeer(new URL(`http://fixture.example:${port}/`),peer,"GET",128,signal());
    assert.equal(response.headers.has("x-private"),false);
    assert.equal(response.headers.get("x-repeated"),"first, second");
  } finally { await stop(server); }
});

for (const [label,headers] of [
  ["comma-separated coding","Content-Encoding: gzip, br\r\n"],
  ["unsupported coding","Content-Encoding: compress\r\n"],
  ["empty coding","Content-Encoding: \r\n"],
  ["duplicate coding","Content-Encoding: gzip\r\nContent-Encoding: br\r\n"],
]) {
  test(`rejects ${label}`,async () => {
    const server = net.createServer(socket => {
      socket.once("data",() => socket.end(
        `HTTP/1.1 200 OK\r\n${headers}Content-Length: 0\r\nConnection: close\r\n\r\n`,
      ));
    });
    const port = await start(server);
    try {
      await assert.rejects(
        requestPeer(new URL(`http://fixture.example:${port}/`),peer,"GET",128,signal()),
        {code:"RESPONSE_ENCODING"},
      );
    } finally { await new Promise(resolve => server.close(resolve)); }
  });
}

for (const [label,locationHeaders] of [
  ["missing", ""],
  ["blank", "Location: \t \r\n"],
  ["duplicate", "Location: /first\r\nLocation: /second\r\n"],
]) {
  test(`rejects ${label} redirect Location headers`,async () => {
    const server = net.createServer(socket => {
      socket.once("data",() => socket.end(
        `HTTP/1.1 302 Found\r\n${locationHeaders}Content-Length: 0\r\nConnection: close\r\n\r\n`,
      ));
    });
    const port = await start(server);
    try {
      await assert.rejects(
        requestPeer(new URL(`http://fixture.example:${port}/`),peer,"GET",128,signal()),
        {code:"REDIRECT"},
      );
    } finally { await new Promise(resolve => server.close(resolve)); }
  });
}

test("a connection reset after receiving request bytes is not eligible for fallback", async () => {
  let requestReceived;
  const received = new Promise((resolve) => { requestReceived = resolve; });
  const server = http.createServer((req) => {
    requestReceived();
    req.socket.destroy();
  });
  const port = await start(server);
  try {
    const pending = requestPeer(new URL(`http://fixture.example:${port}/`),peer,"GET",128,signal());
    await assert.rejects(pending,error => error.code === "RESPONSE_PROTOCOL" && !(error instanceof DialFailure));
    await received;
  } finally { await stop(server); }
});

test("HEAD and bodyless statuses return no body", async () => {
  const server = http.createServer((req, res) => {
    if (req.method === "HEAD") {
      res.writeHead(200, {"content-length":"4","content-encoding":"gzip"});
      res.end("nope");
      return;
    }
    res.writeHead(Number(new URL(req.url, "http://fixture.example").pathname.slice(1)));
    res.end("ignored");
  });
  const port = await start(server);
  try {
    const base = `http://fixture.example:${port}`;
    const head = await requestPeer(new URL(`${base}/`),peer,"HEAD",128,signal());
    assert.equal(head.response.body,null);
    assert.equal(head.response.headers.has("content-length"),false);
    for (const status of [204,205,304]) {
      const {response} = await requestPeer(new URL(`${base}/${status}`),peer,"GET",128,signal());
      assert.equal(response.status,status);
      assert.equal(response.body,null);
    }
  } finally { await stop(server); }
});

for (const [position, size, accepted] of [
  ["below", 16 * 1024 - 64, true],
  ["above", 16 * 1024 + 64, false],
]) {
  test(`response header limit ${position} 16 KiB`, async () => {
    const statusLine = "HTTP/1.1 200 OK\r\n";
    const suffix = "Content-Length: 0\r\nConnection: close\r\n\r\n";
    const base = `${statusLine}X-Pad: \r\n${suffix}`;
    const paddingLength = size - Buffer.byteLength(base);
    const responseHead = `${statusLine}X-Pad: ${"x".repeat(paddingLength)}\r\n${suffix}`;
    assert.equal(Buffer.byteLength(responseHead), size);

    const server = net.createServer(socket => {
      socket.once("data", () => socket.end(responseHead));
    });
    const port = await start(server);
    try {
      const request = requestPeer(
        new URL(`http://fixture.example:${port}/`),
        peer,
        "GET",
        128,
        signal(),
      );
      if (accepted) {
        const {response} = await request;
        assert.equal(response.status, 200);
        assert.equal(await response.text(), "");
      } else {
        await assert.rejects(request, {code: "RESPONSE_PROTOCOL"});
      }
    } finally {
      await new Promise(resolve => server.close(resolve));
    }
  });
}

test("slowly trickled response bytes still obey the total abort deadline", async () => {
  let interval;
  const server = http.createServer((_req,res) => {
    res.writeHead(200);
    interval = setInterval(() => res.write("x"),20);
  });
  const port = await start(server);
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(new SafeFetchError("TIMEOUT")),120);
  try {
    await assert.rejects(
      requestPeer(new URL(`http://fixture.example:${port}/`),peer,"GET",1024,controller.signal),
      {code:"TIMEOUT"},
    );
  } finally {
    clearTimeout(timeout);
    clearInterval(interval);
    await stop(server);
  }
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

// Serves raw bytes on loopback; each part is written separately, then the peer closes.
async function wire(parts, check, method = "GET", maximum = 1000) {
  const sockets = new Set();
  const server = net.createServer(socket => {
    sockets.add(socket);
    socket.on("error", () => {});
    socket.once("data", async () => {
      for (const part of parts) {
        socket.write(part);
        await new Promise(resolve => setTimeout(resolve, 15));
      }
      socket.end();
    });
  });
  const port = await start(server);
  try {
    await check(requestPeer(new URL(`http://fixture.example:${port}/`), peer, method, maximum,
      AbortSignal.timeout(3000)));
  } finally {
    for (const socket of sockets) socket.destroy();
    await new Promise(resolve => server.close(resolve));
  }
}

const rejectsWith = code => pending => assert.rejects(pending, {code});
const head = (...fields) => ["HTTP/1.1 200 OK", ...fields, "Connection: close", "", ""].join("\r\n");
const encoded = (coding, ...body) => [
  head(`Content-Encoding: ${coding}`, `Content-Length: ${Buffer.concat(body).length}`), ...body,
];

for (const [label, statusLine] of [
  ["600", "HTTP/1.1 600 X"], ["999", "HTTP/1.1 999 X"], ["099", "HTTP/1.1 099 X"],
  ["101 without upgrade", "HTTP/1.1 101 Switching Protocols"], ["control bytes in reason", "HTTP/1.1 200 O\u0001K"],
]) {
  test(`status line ${label} is a protocol error`, async () => {
    await wire([`${statusLine}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n`], rejectsWith("RESPONSE_PROTOCOL"));
  });
}

const codings = {gzip: gzipSync, deflate: deflateSync, br: brotliCompressSync};
for (const [coding, encode] of Object.entries(codings)) {
  const body = encode(Buffer.from("hi"));
  test(`${coding}: surplus bytes after the stream are rejected`, async () => {
    for (const surplus of [Buffer.alloc(10, 7), Buffer.alloc(200000, 7), Buffer.alloc(10), Buffer.from("extra")]) {
      await wire(encoded(coding, Buffer.concat([body, surplus])), rejectsWith("RESPONSE_ENCODING"));
      await wire(encoded(coding, body, surplus), rejectsWith("RESPONSE_ENCODING"));
    }
  });

  test(`${coding}: corrupt, truncated and empty streams are encoding errors`, async () => {
    for (const bad of [Buffer.alloc(20, 7), body.subarray(0, -3), Buffer.alloc(0)]) {
      await wire(encoded(coding, bad), rejectsWith("RESPONSE_ENCODING"));
    }
  });

  test(`${coding}: a disconnect inside the stream is a protocol error, not a timeout`, async () => {
    const half = body.subarray(0, body.length - 3);
    for (const parts of [
      [head(`Content-Encoding: ${coding}`, `Content-Length: ${body.length}`), half],
      [head(`Content-Encoding: ${coding}`, "Transfer-Encoding: chunked"),
        `${half.length.toString(16)}\r\n`, half, "\r\n"],
      [head(`Content-Encoding: ${coding}`, `Content-Length: ${body.length + 5}`), body],
    ]) await wire(parts, rejectsWith("RESPONSE_PROTOCOL"));
  });

  test(`${coding}: a stream split across writes and chunks still decodes`, async () => {
    await wire([head(`Content-Encoding: ${coding}`, "Transfer-Encoding: chunked"),
      `${body.length.toString(16)}\r\n`, body, "\r\n", "0\r\n\r\n"],
    async pending => assert.equal(await (await pending).response.text(), "hi"));
  });
}

for (const [coding, encode] of Object.entries(codings)) {
  const body = encode(Buffer.from("hi"));
  const corrupt = Buffer.alloc(20, 7);
  const bad = {corrupt, surplus: Buffer.concat([body, Buffer.from("extra")])};
  test(`${coding}: broken framing outranks a bad coding`, async () => {
    for (const bytes of Object.values(bad)) {
      const chunk = [`${bytes.length.toString(16)}\r\n`, bytes, "\r\n"];
      const chunked = head(`Content-Encoding: ${coding}`, "Transfer-Encoding: chunked");
      for (const parts of [
        [head(`Content-Encoding: ${coding}`, `Content-Length: ${bytes.length + 5}`), bytes],
        [chunked, ...chunk],
        [chunked, ...chunk, "zz\r\n"],
      ]) await wire(parts, rejectsWith("RESPONSE_PROTOCOL"));
      await wire([chunked, ...chunk, "0\r\n\r\n"], rejectsWith("RESPONSE_ENCODING"));
    }
  });
}

test("a bad coding is reported once the extra encoded bytes pass the limit", async () => {
  for (const [coding, encode] of Object.entries(codings)) {
    const first = coding === "gzip"
      ? Buffer.concat([encode(Buffer.from("hi")), Buffer.alloc(4)])
      : encode(Buffer.from("hi"));
    for (const together of [true, false, "corrupt"]) {
      let timer;
      const server = net.createServer(socket => {
        socket.on("error", () => {});
        socket.on("close", () => clearInterval(timer));
        socket.once("data", () => {
          const headers = head(`Content-Encoding: ${coding}`);
          const sent = together === "corrupt" ? Buffer.alloc(20, 7) : first;
          socket.write(together === true ? Buffer.concat([Buffer.from(headers), sent]) : headers);
          if (together !== true) socket.write(sent);
          timer = setInterval(() => socket.write(Buffer.alloc(64)), 5);
        });
      });
      const port = await start(server);
      try {
        await assert.rejects(
          requestPeer(new URL(`http://fixture.example:${port}/`), peer, "GET", 1000, AbortSignal.timeout(3000)),
          {code: "RESPONSE_ENCODING"},
        );
      } finally { await new Promise(resolve => server.close(resolve)); }
    }
  }
});

test("the deadline still applies while the framing of a bad body is read", async () => {
  const server = net.createServer(socket => {
    socket.on("error", () => {});
    socket.once("data", () => socket.write(
      head("Content-Encoding: gzip", "Content-Length: 50") + "not gzip at all, and then silence",
    ));
  });
  const port = await start(server);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(new SafeFetchError("TIMEOUT")), 200);
  try {
    await assert.rejects(
      requestPeer(new URL(`http://fixture.example:${port}/`), peer, "GET", 1000, controller.signal),
      {code: "TIMEOUT"},
    );
  } finally {
    clearTimeout(timer);
    await new Promise(resolve => server.close(resolve));
  }
});

for (const [label, bytes] of [
  ["no response bytes", ""],
  ["a partial status line", "HTTP/1.1 2"],
  ["a status line only", "HTTP/1.1 200 OK\r\n"],
  ["partial headers", "HTTP/1.1 200 OK\r\nX-A: b\r\n"],
  ["a partial Location", "HTTP/1.1 302 Found\r\nLocation: /pa"],
  ["only an interim response", "HTTP/1.1 100 Continue\r\n\r\n"],
  ["a cut 205", "HTTP/1.1 205 Reset\r\nContent-Length: 5\r\n\r\nab"],
  ["a cut gzip 205", "HTTP/1.1 205 Reset\r\nContent-Encoding: gzip\r\nContent-Length: 5\r\n\r\nab"],
]) {
  test(`closing after ${label} is a protocol error`, async () => {
    await wire([bytes], rejectsWith("RESPONSE_PROTOCOL"));
  });
}

test("a reset inside a body is a protocol error", async () => {
  for (const coding of ["identity", "gzip"]) {
    const server = net.createServer(socket => {
      socket.once("data", () => socket.write(
        head(`Content-Encoding: ${coding}`, "Content-Length: 50") + "\u001f\u008b",
        () => setTimeout(() => socket.resetAndDestroy(), 30),
      ));
    });
    const port = await start(server);
    try {
      await assert.rejects(
        requestPeer(new URL(`http://fixture.example:${port}/`), peer, "GET", 1000, signal()),
        {code: "RESPONSE_PROTOCOL"},
      );
    } finally { await new Promise(resolve => server.close(resolve)); }
  }
});

test("transfer codings other than a single chunked are protocol errors", async () => {
  const body = gzipSync(Buffer.from("hi"));
  const framed = [`${body.length.toString(16)}\r\n`, body, "\r\n0\r\n\r\n"];
  for (const fields of [
    ["Transfer-Encoding: gzip, chunked"],
    ["Transfer-Encoding: gzip", "Transfer-Encoding: chunked"],
    ["Transfer-Encoding: chunked, chunked"],
  ]) {
    for (const status of ["200 OK", "302 Found"]) {
      await wire([`HTTP/1.1 ${status}\r\nLocation: /next\r\n${fields.join("\r\n")}\r\n\r\n`, ...framed],
        rejectsWith("RESPONSE_PROTOCOL"));
    }
  }
  await wire([head("Transfer-Encoding: Chunked"), "2\r\nhi\r\n0\r\n\r\n"],
    async pending => assert.equal(await (await pending).response.text(), "hi"));
});

test("a transfer coding the parser does not read as chunked is a protocol error", async () => {
  // Node frames these until close, so trimming them would hand raw chunk framing to the caller.
  for (const value of ["chunked\t", "chunked\xa0", "\xa0chunked", "chunked \t"]) {
    for (const body of ["2\r\nok\r\n0\r\n\r\n", "5\r\nab"]) {
      await wire([Buffer.from(`HTTP/1.1 200 OK\r\nTransfer-Encoding: ${value}\r\n\r\n${body}`, "latin1")],
        rejectsWith("RESPONSE_PROTOCOL"));
    }
  }
  // The final head is found behind blank lines and an interim one, and across writes.
  await wire(["\r\nHTTP/1.1 103 Early Hints\r\n\r\nHTTP/1.1 200 OK\r\nTransfer-Encoding: chunked", "\t\r\n\r\n5\r\nab"],
    rejectsWith("RESPONSE_PROTOCOL"));
  await wire([head("Transfer-Encoding:\t chunked  "), "2\r\nhi\r\n0\r\n\r\n"],
    async pending => assert.equal(await (await pending).response.text(), "hi"));
});

test("only HTTP status lines are accepted, so no other protocol can hide a final head", async () => {
  const final = "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\t\r\n\r\n5\r\nab";
  for (const protocol of ["RTSP/1.0", "RTSP/2.0", "ICE/1.0"]) {
    await wire([`${protocol} 100 Continue\r\nConnection: keep-alive\r\n\r\n${final}`], rejectsWith("RESPONSE_PROTOCOL"));
    await wire([`${protocol} 200 OK\r\nContent-Length: 2\r\n\r\nok`], rejectsWith("RESPONSE_PROTOCOL"));
  }
});

test("a head padded with whitespace past the raw limit is a protocol error", async () => {
  await wire([`HTTP/1.1 200 OK\r\nX:${" ".repeat(140_000)}a\r\nContent-Length: 0\r\n\r\n`],
    rejectsWith("RESPONSE_PROTOCOL"));
  await wire([`HTTP/1.1 200 OK\r\nX:${" ".repeat(20_000)}a\r\nContent-Length: 2\r\n\r\nok`],
    async pending => assert.equal(await (await pending).response.text(), "ok"));
});

test("a lenient parser enabled for the process does not apply to library requests", async () => {
  const script = `
    import net from "node:net";
    import { requestPeer } from ${JSON.stringify(new URL("../dist/esm/transport.js", import.meta.url).href)};
    const server = net.createServer(socket => socket.once("data",
      () => socket.end("HTTP/1.1 200 OK\\nTransfer-Encoding: chunked\\t\\n\\n5\\r\\nhel")));
    await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
    try {
      await requestPeer(new URL("http://fixture.example:" + server.address().port + "/"), "127.0.0.1", "GET", 1024,
        AbortSignal.timeout(3000));
      console.log("accepted");
    } catch (error) { console.log(error.code); }
    server.close();`;
  const { stdout } = await promisify(execFile)(process.execPath,
    ["--insecure-http-parser", "--input-type=module", "-e", script]);
  assert.equal(stdout.trim(), "RESPONSE_PROTOCOL");
});

test("many tiny headers within the parser's own limit are accepted", async () => {
  await wire([`HTTP/1.1 200 OK\r\n${"a: \r\n".repeat(16_000)}Content-Length: 2\r\n\r\nok`],
    async pending => assert.equal(await (await pending).response.text(), "ok"));
});

test("a 205 body is checked for its coding and then discarded", async () => {
  const reset = (fields, body) => [
    ["HTTP/1.1 205 Reset", ...fields, `Content-Length: ${body.length}`, "", ""].join("\r\n"), body,
  ];
  const gzip = ["Content-Encoding: gzip"];
  const good = gzipSync(Buffer.from("hi"));
  for (const body of [Buffer.alloc(20, 7), Buffer.concat([good, Buffer.from("extra")])]) {
    await wire(reset(gzip, body), rejectsWith("RESPONSE_ENCODING"));
  }
  for (const [fields, body] of [[gzip, good], [gzip, Buffer.alloc(0)], [[], Buffer.alloc(0)], [[], Buffer.from("x")]]) {
    await wire(reset(fields, body), async pending => assert.equal((await pending).response.body, null));
  }
});

test("concatenated gzip members stay supported", async () => {
  const member = gzipSync(Buffer.from("hi"));
  for (const body of [[Buffer.concat([member, member])], [member, member]]) {
    await wire(encoded("gzip", ...body), async pending => assert.equal(await (await pending).response.text(), "hihi"));
  }
});

test("headers beyond Node's default count cap are not dropped", async () => {
  const filler = "a:\r\n".repeat(2000);
  const respond = (status, tail) => [`HTTP/1.1 ${status}\r\n${filler}${tail}Content-Length: 0\r\n\r\n`];
  await wire(respond("200 OK", "Content-Encoding: zstd\r\n"), rejectsWith("RESPONSE_ENCODING"));
  await wire(["HTTP/1.1 302 Found\r\nLocation: /one\r\n" + filler + "Location: /two\r\nContent-Length: 0\r\n\r\n"],
    rejectsWith("REDIRECT"));
});

test("truncated compressed responses are encoding errors", async () => {
  const compressed = gzipSync(Buffer.alloc(256, 65)).subarray(0, -4);
  const server = http.createServer((_req, res) => {
    res.writeHead(200, {"content-encoding":"gzip"});
    res.end(compressed);
  });
  const port = await start(server);
  try {
    await assert.rejects(
      requestPeer(new URL(`http://fixture.example:${port}`), peer, "GET", 512, signal()),
      {code:"RESPONSE_ENCODING"},
    );
  } finally { await stop(server); }
});

test("truncated identity responses fail as protocol errors", async () => {
  const server = net.createServer(socket => {
    socket.once("data", () => socket.end(
      "HTTP/1.1 200 OK\r\nContent-Length: 10\r\nConnection: close\r\n\r\nshort",
    ));
  });
  const port = await start(server);
  try {
    await assert.rejects(
      requestPeer(new URL(`http://fixture.example:${port}`), peer, "GET", 128, signal()),
      {code:"RESPONSE_PROTOCOL"},
    );
  } finally { await new Promise(resolve => server.close(resolve)); }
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

test("untrusted TLS certificates are rejected", async () => {
  const server = https.createServer({cert:await readFile(cert),key:await readFile(key)},(_req,res) => res.end("unsafe"));
  const port = await start(server);
  try {
    const moduleUrl = new URL("../dist/esm/transport.js",import.meta.url).href;
    const script = `import assert from 'node:assert/strict';
      import {requestPeer} from ${JSON.stringify(moduleUrl)};
      await assert.rejects(
        requestPeer(new URL('https://fixture.example:'+process.argv[1]+'/'),'127.0.0.1','GET',128,AbortSignal.timeout(5000)),
        {code:'TLS'}
      );`;
    const env = {...process.env};
    delete env.NODE_EXTRA_CA_CERTS;
    await promisify(execFile)(process.execPath,["--input-type=module","-e",script,String(port)],{env});
  } finally { await stop(server); }
});

test("proxy environment variables cannot redirect the pinned request", async () => {
  let targetRequests = 0;
  let proxyRequests = 0;
  const target = http.createServer((_req,res) => {
    targetRequests++;
    res.end("direct");
  });
  const targetPort = await start(target);
  const proxy = http.createServer((_req,res) => {
    proxyRequests++;
    res.writeHead(502);
    res.end("proxy must not be used");
  });
  const proxyPort = await start(proxy);
  try {
    const moduleUrl = new URL("../dist/esm/transport.js",import.meta.url).href;
    const script = `import assert from 'node:assert/strict';
      import {requestPeer} from ${JSON.stringify(moduleUrl)};
      const result = await requestPeer(new URL('http://fixture.example:'+process.argv[1]+'/'),'127.0.0.1','GET',128,AbortSignal.timeout(5000));
      assert.equal(await result.response.text(),'direct');`;
    const proxyUrl = `http://127.0.0.1:${proxyPort}`;
    await promisify(execFile)(process.execPath,["--input-type=module","-e",script,String(targetPort)],{
      env:{...process.env,NODE_USE_ENV_PROXY:"1",HTTP_PROXY:proxyUrl,http_proxy:proxyUrl,
        HTTPS_PROXY:proxyUrl,https_proxy:proxyUrl,ALL_PROXY:proxyUrl,all_proxy:proxyUrl,NO_PROXY:"",no_proxy:""},
    });
    assert.equal(targetRequests,1);
    assert.equal(proxyRequests,0);
  } finally { await Promise.all([stop(target),stop(proxy)]); }
});

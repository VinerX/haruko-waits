#!/usr/bin/env node
"use strict";

/**
 * NeuroHaruko Bridge.
 *
 * Exposes a small local HTTP API for the browser build and keeps a persistent
 * TCP connection to the NeuroMita Python server. No LLM logic lives here.
 */

const http = require("node:http");
const net = require("node:net");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");

const VERSION = "0.1.0";
const ALLOWED_ACTIONS = new Set([
  "hello",
  "get_settings",
  "create_task",
  "get_task_status",
  "speech_state",
  "asr_ptt_state",
]);
const AUDIO_EXTENSIONS = new Set([".wav", ".mp3", ".ogg", ".opus", ".flac", ".m4a"]);
const MAX_BODY_BYTES = 1024 * 1024;
const MAX_AUDIO_BYTES = 64 * 1024 * 1024;
const AUDIO_TOKEN_TTL_MS = 30 * 60 * 1000;
const AUDIO_TOKEN_LIMIT = 64;

function readOption(name, fallback) {
  const prefix = `--${name}=`;
  const direct = process.argv.find((value) => value.startsWith(prefix));
  if (direct) return direct.slice(prefix.length);
  const index = process.argv.indexOf(`--${name}`);
  if (index >= 0 && process.argv[index + 1]) return process.argv[index + 1];
  return fallback;
}

const CONFIG = {
  host: readOption("host", process.env.NH_HOST || "127.0.0.1"),
  httpPort: Number(readOption("http-port", process.env.NH_HTTP_PORT || 41234)),
  pythonHost: readOption("python-host", process.env.NH_PYTHON_HOST || "127.0.0.1"),
  pythonPort: Number(readOption("python-port", process.env.NH_PYTHON_PORT || 12345)),
  clientRole: readOption("client-role", process.env.NH_CLIENT_ROLE || "game"),
};

const state = {
  socket: null,
  connected: false,
  connecting: false,
  sessionId: "",
  lastError: "",
  connectedAt: 0,
  reconnectDelay: 1000,
  reconnectTimer: null,
  tcpBuffer: "",
  clients: new Set(),
  audioTokens: new Map(),
};

function log(message) {
  const stamp = new Date().toISOString().slice(11, 19);
  process.stdout.write(`[${stamp}] ${message}\n`);
}

function publicStatus() {
  return {
    bridge: VERSION,
    python: {
      connected: state.connected,
      host: CONFIG.pythonHost,
      port: CONFIG.pythonPort,
      session_id: state.sessionId,
      connected_at: state.connectedAt,
      last_error: state.lastError,
    },
    clients: state.clients.size,
  };
}

function sendEvent(eventName, payload) {
  const frame = `event: ${eventName}\ndata: ${JSON.stringify(payload)}\n\n`;
  for (const response of state.clients) {
    try {
      response.write(frame);
    } catch {
      state.clients.delete(response);
    }
  }
}

function broadcastStatus() {
  sendEvent("status", publicStatus());
}

function writeToPython(payload) {
  if (!state.connected || !state.socket || state.socket.destroyed) return false;
  state.socket.write(`${JSON.stringify(payload)}\n`);
  return true;
}

function handlePythonMessage(rawLine) {
  const line = rawLine.trim();
  if (!line) return;

  let message;
  try {
    message = JSON.parse(line);
  } catch (error) {
    log(`Python sent invalid JSON: ${error.message}`);
    return;
  }

  if (message && message.type === "hello_ack") {
    state.sessionId = String(message.session_id || "");
    log(`hello_ack role=${message.client_role} input=${message.owns_player_input}`);
    broadcastStatus();
  }

  if (message && message.type === "task_update") {
    attachAudioToken(message);
  }

  sendEvent("message", message);
}

function attachAudioToken(message) {
  const body = message.body;
  if (!body || typeof body !== "object" || !body.result || typeof body.result !== "object") {
    return;
  }

  const audioPath = String(body.result.voiceover_path || "").trim();
  if (!audioPath) return;

  const extension = path.extname(audioPath).toLowerCase();
  if (!AUDIO_EXTENSIONS.has(extension)) {
    log(`Ignoring unsupported audio extension: ${extension || "<none>"}`);
    return;
  }

  let stat;
  try {
    stat = fs.statSync(audioPath);
  } catch {
    log(`Audio file is not readable: ${audioPath}`);
    return;
  }
  if (!stat.isFile() || stat.size <= 0 || stat.size > MAX_AUDIO_BYTES) {
    log(`Audio file rejected: ${audioPath}`);
    return;
  }

  pruneAudioTokens();
  const token = crypto.randomUUID();
  state.audioTokens.set(token, { path: audioPath, createdAt: Date.now(), size: stat.size });
  body.result.audio_url = `/api/audio/${token}`;
  body.result.audio_duration_hint = 0;
}

function pruneAudioTokens() {
  const now = Date.now();
  for (const [token, entry] of state.audioTokens) {
    if (now - entry.createdAt > AUDIO_TOKEN_TTL_MS) state.audioTokens.delete(token);
  }
  while (state.audioTokens.size >= AUDIO_TOKEN_LIMIT) {
    const oldest = state.audioTokens.keys().next().value;
    state.audioTokens.delete(oldest);
  }
}

function connectToPython() {
  if (state.connected || state.connecting) return;
  state.connecting = true;
  state.lastError = "";

  const socket = net.createConnection({ host: CONFIG.pythonHost, port: CONFIG.pythonPort });
  state.socket = socket;
  socket.setNoDelay(true);
  socket.setEncoding("utf8");

  socket.on("connect", () => {
    state.connected = true;
    state.connecting = false;
    state.connectedAt = Date.now();
    state.reconnectDelay = 1000;
    state.tcpBuffer = "";
    log(`connected to NeuroMita at ${CONFIG.pythonHost}:${CONFIG.pythonPort}`);
    writeToPython({ action: "hello", client_role: CONFIG.clientRole });
    broadcastStatus();
  });

  socket.on("data", (chunk) => {
    state.tcpBuffer += chunk;
    let newline = state.tcpBuffer.indexOf("\n");
    while (newline >= 0) {
      const line = state.tcpBuffer.slice(0, newline);
      state.tcpBuffer = state.tcpBuffer.slice(newline + 1);
      handlePythonMessage(line);
      newline = state.tcpBuffer.indexOf("\n");
    }
  });

  socket.on("error", (error) => {
    state.lastError = error.message;
    log(`python socket error: ${error.message}`);
  });

  socket.on("close", () => {
    const wasConnected = state.connected;
    state.connected = false;
    state.connecting = false;
    state.sessionId = "";
    state.socket = null;
    if (wasConnected) log("python connection closed");
    broadcastStatus();
    scheduleReconnect();
  });
}

function scheduleReconnect() {
  if (state.reconnectTimer) return;
  state.reconnectTimer = setTimeout(() => {
    state.reconnectTimer = null;
    connectToPython();
  }, state.reconnectDelay);
  state.reconnectDelay = Math.min(10000, Math.round(state.reconnectDelay * 1.7));
}

function readJsonBody(request) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    request.on("data", (chunk) => {
      size += chunk.length;
      if (size > MAX_BODY_BYTES) {
        reject(new Error("body too large"));
        request.destroy();
        return;
      }
      chunks.push(chunk);
    });
    request.on("end", () => {
      try {
        resolve(JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}"));
      } catch (error) {
        reject(new Error(`invalid json: ${error.message}`));
      }
    });
    request.on("error", reject);
  });
}

function sendJson(response, statusCode, payload) {
  const body = JSON.stringify(payload);
  response.writeHead(statusCode, {
    "Content-Type": "application/json; charset=utf-8",
    "Content-Length": Buffer.byteLength(body),
    "Cache-Control": "no-store",
    "Access-Control-Allow-Origin": "*",
  });
  response.end(body);
}

function serveAudio(request, response, token) {
  const entry = state.audioTokens.get(token);
  if (!entry) {
    sendJson(response, 404, { error: "audio_token_not_found" });
    return;
  }

  let stat;
  try {
    stat = fs.statSync(entry.path);
  } catch {
    sendJson(response, 404, { error: "audio_file_missing" });
    return;
  }

  const extension = path.extname(entry.path).toLowerCase();
  const contentType = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
    ".opus": "audio/ogg",
    ".flac": "audio/flac",
    ".m4a": "audio/mp4",
  }[extension] || "application/octet-stream";

  const headers = {
    "Content-Type": contentType,
    "Cache-Control": "no-store",
    "Accept-Ranges": "bytes",
    "Access-Control-Allow-Origin": "*",
  };

  const range = request.headers.range;
  if (range) {
    const match = /^bytes=(\d*)-(\d*)$/.exec(range);
    if (match) {
      const start = match[1] ? Number(match[1]) : 0;
      const end = match[2] ? Math.min(Number(match[2]), stat.size - 1) : stat.size - 1;
      if (start <= end) {
        response.writeHead(206, {
          ...headers,
          "Content-Range": `bytes ${start}-${end}/${stat.size}`,
          "Content-Length": end - start + 1,
        });
        fs.createReadStream(entry.path, { start, end }).pipe(response);
        return;
      }
    }
  }

  response.writeHead(200, { ...headers, "Content-Length": stat.size });
  fs.createReadStream(entry.path).pipe(response);
}

const server = http.createServer(async (request, response) => {
  const url = new URL(request.url, `http://${CONFIG.host}:${CONFIG.httpPort}`);

  if (request.method === "OPTIONS") {
    response.writeHead(204, {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Access-Control-Max-Age": "600",
    });
    response.end();
    return;
  }

  if (request.method === "GET" && url.pathname === "/api/health") {
    sendJson(response, 200, publicStatus());
    return;
  }

  if (request.method === "GET" && url.pathname === "/api/events") {
    response.writeHead(200, {
      "Content-Type": "text/event-stream; charset=utf-8",
      "Cache-Control": "no-store",
      Connection: "keep-alive",
      "X-Accel-Buffering": "no",
      "Access-Control-Allow-Origin": "*",
    });
    response.write("retry: 2000\n\n");
    response.write(`event: status\ndata: ${JSON.stringify(publicStatus())}\n\n`);
    state.clients.add(response);

    const heartbeat = setInterval(() => {
      try {
        response.write(": keep-alive\n\n");
      } catch {
        clearInterval(heartbeat);
      }
    }, 15000);

    request.on("close", () => {
      clearInterval(heartbeat);
      state.clients.delete(response);
    });
    return;
  }

  if (request.method === "POST" && url.pathname === "/api/rpc") {
    let payload;
    try {
      payload = await readJsonBody(request);
    } catch (error) {
      sendJson(response, 400, { error: error.message });
      return;
    }

    if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
      sendJson(response, 400, { error: "payload_must_be_object" });
      return;
    }
    if (!ALLOWED_ACTIONS.has(payload.action)) {
      sendJson(response, 400, { error: `action_not_allowed: ${payload.action}` });
      return;
    }
    // Python сверяет session_id с идентификатором клиента, а его знает только мост.
    if (payload.action === "asr_ptt_state") {
      if (!state.sessionId) {
        sendJson(response, 503, { error: "python_session_unknown" });
        return;
      }
      payload.session_id = state.sessionId;
    }
    if (!state.connected) {
      sendJson(response, 503, { error: "python_unavailable", detail: state.lastError });
      return;
    }

    if (!writeToPython(payload)) {
      sendJson(response, 503, { error: "python_write_failed" });
      return;
    }
    sendJson(response, 202, { ok: true });
    return;
  }

  if (request.method === "GET" && url.pathname.startsWith("/api/audio/")) {
    serveAudio(request, response, url.pathname.slice("/api/audio/".length));
    return;
  }

  sendJson(response, 404, { error: "not_found" });
});

server.listen(CONFIG.httpPort, CONFIG.host, () => {
  log(`NeuroHaruko Bridge ${VERSION} on http://${CONFIG.host}:${CONFIG.httpPort}`);
  log(`Python target ${CONFIG.pythonHost}:${CONFIG.pythonPort}`);
  connectToPython();
});

function shutdown() {
  log("shutting down");
  if (state.reconnectTimer) clearTimeout(state.reconnectTimer);
  for (const response of state.clients) {
    try {
      response.end();
    } catch {}
  }
  state.clients.clear();
  if (state.socket) state.socket.destroy();
  server.close(() => process.exit(0));
  setTimeout(() => process.exit(0), 1500).unref();
}

process.on("SIGINT", shutdown);
process.on("SIGTERM", shutdown);

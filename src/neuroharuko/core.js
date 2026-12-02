(function (NH) {
  "use strict";

  const STORAGE_KEY = "neuroharuko.bridgeUrl";
  const CHARACTER_KEY = "neuroharuko.character";
  const DEFAULT_BRIDGE_URL = "http://127.0.0.1:41234";

  function readBridgeUrl() {
    if (location.protocol === "http:" && location.pathname === "/Haruko-Zhdet.html" &&
        ["127.0.0.1", "localhost"].includes(location.hostname)) return location.origin;
    try {
      return window.localStorage.getItem(STORAGE_KEY) || DEFAULT_BRIDGE_URL;
    } catch {
      return DEFAULT_BRIDGE_URL;
    }
  }

  NH.version = "0.1.2";
  NH.defaultCharacterId = "Cappie";
  NH.characterId = NH.defaultCharacterId;
  try { NH.characterId = localStorage.getItem(CHARACTER_KEY) || NH.defaultCharacterId; } catch {}
  NH.game = null;
  NH.mode = "menu";
  NH.config = {
    bridgeUrl: readBridgeUrl().replace(/\/+$/, ""),
  };

  NH.setCharacter = function setCharacter(id) {
    NH.characterId = id;
    try { localStorage.setItem(CHARACTER_KEY, id); } catch {}
  };

  NH.setBridgeUrl = function setBridgeUrl(url) {
    const normalized = String(url || "").trim().replace(/\/+$/, "");
    if (!normalized) return;
    NH.config.bridgeUrl = normalized;
    try {
      window.localStorage.setItem(STORAGE_KEY, normalized);
    } catch {}
  };

  NH.log = function log(...args) {
    console.log("[NeuroHaruko]", ...args);
  };

  NH.warn = function warn(...args) {
    console.warn("[NeuroHaruko]", ...args);
  };

  NH.t = function translate(text) {
    const tr = window.__hkTr;
    return typeof tr === "function" ? tr(text) : text;
  };

  NH.uuid = function uuid() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      return window.crypto.randomUUID();
    }
    return "nh-" + Date.now().toString(16) + "-" + Math.random().toString(16).slice(2, 10);
  };

  NH.attachGame = function attachGame(game) {
    NH.game = game;
    NH.log("game handle attached");
    if (NH.onGameReady) {
      try {
        NH.onGameReady(game);
      } catch (error) {
        NH.warn("game-ready hook failed", error);
      }
    }
  };

  NH.waitForGame = function waitForGame(timeoutMs = 120000) {
    if (window.__neuroharukoGame) return Promise.resolve(window.__neuroharukoGame);
    return new Promise((resolve, reject) => {
      const started = Date.now();
      const timer = setInterval(() => {
        if (window.__neuroharukoGame) {
          clearInterval(timer);
          resolve(window.__neuroharukoGame);
          return;
        }
        if (Date.now() - started > timeoutMs) {
          clearInterval(timer);
          reject(new Error("game handle timeout"));
        }
      }, 100);
    });
  };

  NH.roomName = function roomName(game, point) {
    try {
      const room = game.zone && game.zone.roomAt(point.x, point.z);
      return (room && room.name) || "unknown";
    } catch {
      return "unknown";
    }
  };

  NH.distance = function distance(a, b) {
    return Math.hypot(a.x - b.x, a.z - b.z);
  };
})(window.NeuroHaruko = window.NeuroHaruko || {});

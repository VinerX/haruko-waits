(function (NH) {
  "use strict";

  const CHARS_PER_SECOND = 14;
  const MIN_SEGMENT_SECONDS = 1.6;
  const REPLY_TIMEOUT_MS = 45000;
  const TERMINAL = new Set([
    "SUCCESS",
    "FAILED_ON_VOICEOVER",
    "FAILED_ON_GENERATION",
    "FAILED",
    "CANCELLED",
    "ABORTED",
  ]);

  function nextFrame() {
    return new Promise((resolve) => {
      if (typeof requestAnimationFrame === "function") requestAnimationFrame(resolve);
      else setTimeout(resolve, 33);
    });
  }

  function normalizeSegments(result) {
    const segments = Array.isArray(result.segments) ? result.segments : [];
    const usable = segments.filter((segment) => segment && String(segment.text || "").trim());
    if (usable.length) return usable;
    const text = String(result.response || "").trim();
    return text ? [{ text: text }] : [];
  }

  function buildTimeline(segments, totalDuration) {
    const weights = segments.map((segment) => Math.max(1, String(segment.text || "").length));
    const sum = weights.reduce((acc, value) => acc + value, 0);
    const timeline = [];
    let cursor = 0;
    for (let index = 0; index < segments.length; index += 1) {
      const duration = totalDuration
        ? (totalDuration * weights[index]) / sum
        : Math.max(MIN_SEGMENT_SECONDS, weights[index] / CHARS_PER_SECOND);
      timeline.push({
        segment: segments[index],
        start: cursor,
        end: cursor + duration,
        duration: duration,
      });
      cursor += duration;
    }
    return timeline;
  }

  class ChatApp {
    constructor(game) {
      this.game = game;
      this.bridge = new NH.BridgeClient(NH.config.bridgeUrl);
      this.voice = new NH.VoicePlayer(game);
      this.actions = new NH.ActionDispatcher(game);
      this.ui = new NH.ChatUI({
        onSend: (text) => this.send(text),
        onClose: () => this.close(),
        onCharacter: (id) => NH.setCharacter(id),
      });
      this.ptt = new NH.PttController(this);
      this.isOpen = false;
      this.keyGuard = null;
      this.cursorState = null;
      this.previousInputEnabled = true;
      this.pending = new Map();
      this.byUid = new Map();
      this.playToken = 0;
      this.speaking = false;
      this.speechId = "";
      this.playWatchdog = null;
      this.playEntry = null;
      this.captionPoint = game.engine.camera.position.clone();
      this.captionScreen = this.captionPoint.clone();
      this.worldCaption = document.createElement("div");
      this.worldCaption.className = "nh-world-caption";
      this.worldCaption.hidden = true;
      document.body.appendChild(this.worldCaption);
      this.bindTypingFocus();
    }

    bindTypingFocus() {
      this.ui.root.addEventListener("focusin", () => {
        if (this.isOpen) { this.ptt.cancel(); this.clearKeys(); this.game.input.enabled = false; }
      });
      this.ui.root.addEventListener("focusout", (event) => {
        if (this.ui.root.contains(event.relatedTarget)) return;
        if (this.isOpen) { this.clearKeys(); this.game.input.enabled = this.previousInputEnabled; }
      });
    }

    start() {
      this.bridge.on("status", (status) => this.onStatus(status));
      this.bridge.on("message", (message) => this.onMessage(message));
      this.ptt.start();
      this.ui.setStatus(NH.t("проверяем связь…"), "busy");
    }

    onStatus(status) {
      this.ptt.onStatus(status);
      if (!this.bridge.connected) {
        this.ui.setCharacters([], NH.characterId);
        if (this.speaking) this.cancelPlayback();
      }
      const python = status && status.python;
      if (!python || !python.connected) {
        const reason = python && python.last_error ? " (" + python.last_error + ")" : "";
        this.ui.setStatus(NH.t("Python не подключён") + reason, "offline");
        return;
      }
      this.ui.setStatus(NH.t("связь с NeuroMita есть"), "online");
    }

    open() {
      if (this.isOpen) return;
      if (this.game.ui.modal) return;
      if (!this.bridge.authenticate()) {
        this.ui.setStatus(NH.t("Для связи запустите NeuroHaruko.cmd"), "offline");
      }
      this.ptt.refreshSettings();
      this.isOpen = true;
      this.ui.show();
      document.body.classList.add("nh-dock-open");
      this.releasePointer();
      this.clearKeys();
      this.previousInputEnabled = this.game.input.enabled !== false;
      this.game.input.enabled = this.previousInputEnabled;
      this.keyGuard = (event) => this.guardKey(event);
      window.addEventListener("keydown", this.keyGuard, true);
      this.ui.scroll();
    }

    close() {
      this.ptt.cancel();
      if (!this.isOpen) return;
      this.isOpen = false;
      if (this.keyGuard) {
        window.removeEventListener("keydown", this.keyGuard, true);
        this.keyGuard = null;
      }
      this.cancelPlayback();
      this.ui.clearThinking();
      this.ui.setBusy(false);
      this.ui.hide();
      document.body.classList.remove("nh-dock-open");
      this.clearKeys();
      this.game.input.enabled = this.previousInputEnabled;
      this.restorePointer();
    }

    guardKey(event) {
      if (this.game.ui.modal) return;
      if (event.code === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        this.close();
        return;
      }
      if (event.code === "Enter" && !this.ui.root.contains(event.target)) {
        event.preventDefault();
        event.stopPropagation();
        this.ui.focus();
      }
    }

    releasePointer() {
      const game = this.game;
      this.cursorState = {
        cursorGame: Boolean(game.cursorGame),
        relockEnabled: Boolean(game.relockEnabled),
      };
      game.cursorGame = true;
      if (document.exitPointerLock) document.exitPointerLock();
    }

    restorePointer() {
      const state = this.cursorState;
      if (!state) return;
      const game = this.game;
      game.cursorGame = state.cursorGame;
      game.relockEnabled = state.relockEnabled;
      this.cursorState = null;
      if (!game.inPlay || game.engine.paused) return;
      game.input.wantLock = true;
      if (typeof game.relock === "function") game.relock();
    }

    clearKeys() {
      const input = this.game.input;
      if (input && input.keys && typeof input.keys.clear === "function") input.keys.clear();
    }

    async send(text) {
      this.ptt.cancel();
      if (!this.bridge.connected) {
        this.ui.addSystem(this.describeError({ message: "python_unavailable" }));
        return;
      }

      this.cancelPlayback();
      this.ui.addUser(text);
      this.ui.setBusy(true);
      this.ui.showThinking(NH.t("Харуко печатает"));

      const snapshot = NH.Prompt.buildSnapshot(this.game, "sandbox");
      const context = NH.Prompt.buildContext(snapshot);
      const reqId = NH.uuid();
      const character = NH.characterId;
      const entry = { reqId, character, uid: "", status: "", result: null, textShown: false, timer: null };
      this.pending.set(reqId, entry);

      try {
        await this.bridge.send({
          action: "create_task",
          type: "answer",
          character,
          sender: "Player",
          participants: [character],
          origin_message_id: "",
          req_id: reqId,
          data: { message: text },
          context: context,
        });
      } catch (error) {
        this.finish(entry);
        this.ui.clearThinking();
        this.ui.setBusy(false);
        this.ui.addSystem(this.describeError(error));
        return;
      }

      if (!this.pending.has(reqId) || entry.textShown) return;
      entry.timer = setTimeout(() => {
        this.finish(entry);
        this.ui.clearThinking();
        this.ui.setBusy(false);
        this.ui.addSystem(NH.t("Python не ответил за 45 секунд. Проверьте модель и подключение игры."));
      }, REPLY_TIMEOUT_MS);
    }

    onMessage(message) {
      if (message?.type === "loaded_settings") {
        const ids = Object.keys(message.body?.characters_stats || {});
        if (ids.length) {
          const preferred = [NH.characterId, NH.defaultCharacterId, ids[0]].find(id => ids.includes(id));
          if (preferred !== NH.characterId) NH.setCharacter(preferred);
          this.ui.setCharacters(ids, NH.characterId);
        }
      }
      if (this.ptt.handleMessage(message)) return;
      if (!message || message.type !== "task_update") return;
      const body = message.body || {};
      const status = String(message.status || body.status || "");
      const uid = String(message.uid || body.uid || "");
      const reqId = body.data && body.data.req_id;

      let entry = reqId ? this.pending.get(reqId) : null;
      if (!entry && uid) entry = this.byUid.get(uid);
      if (!entry) return;

      if (uid) {
        entry.uid = uid;
        this.byUid.set(uid, entry);
      }
      entry.status = status;

      const result = body.result && typeof body.result === "object" ? body.result : {};
      if (Object.keys(result).length) {
        entry.result = Object.assign({}, entry.result || {}, result);
      }

      if (entry.result && entry.result.response && !entry.textShown) {
        entry.textShown = true;
        clearTimeout(entry.timer);
        this.ui.addReply(String(entry.result.response));
      }

      if (TERMINAL.has(status) && !entry.completed) { entry.completed = true; this.complete(entry, body, status); }
    }

    complete(entry, body, status) {
      clearTimeout(entry.timer);
      const result = entry.result || {};

      if (status === "ABORTED") {
        this.finish(entry);
        this.ui.clearThinking();
        this.ui.setBusy(false);
        this.ui.addSystem(
          NH.t("NeuroMita отклонила запрос. В разделе «Игра» выключите блокировку игровых запросов.")
        );
        return;
      }

      if (!result.response) {
        this.finish(entry);
        this.ui.clearThinking();
        this.ui.setBusy(false);
        const reason = body.error ? ": " + body.error : "";
        this.ui.addSystem(NH.t("Модель не вернула ответ") + reason);
        return;
      }

      this.play(entry).catch((error) => {
        NH.warn("reply playback failed", error);
        this.finish(entry);
        this.ui.clearThinking();
        this.ui.setBusy(false);
      });
    }

    play(entry) {
      this.cancelPlayback();
      const token = ++this.playToken;
      this.playEntry = entry;
      this.speechId = NH.uuid();
      this.setSpeaking(true);
      this.playWatchdog = setTimeout(() => {
        if (token !== this.playToken) return;
        this.cancelPlayback();
        this.ui.setStatus(NH.t("Озвучка прервана: превышено время ожидания"), "offline");
      }, 180000);
      return this.playReply(entry, token).finally(() => {
        if (token !== this.playToken) return;
        clearTimeout(this.playWatchdog);
        this.playWatchdog = null;
        this.playEntry = null;
        this.setSpeaking(false);
      });
    }

    setSpeaking(active) {
      if (this.speaking === active) return;
      this.speaking = active;
      if (active) this.ptt.cancel();
      const speechId = this.speechId;
      if (!this.bridge.connected || !speechId) return;
      this.bridge.send({
        action: "speech_state", active, character: this.playEntry?.character,
        speech_id: speechId, duration_sec: active ? 180 : 0,
      }).catch(error => NH.warn("speech_state delivery failed", error));
    }

    async playReply(entry, token) {
      const result = entry.result || {};
      const segments = normalizeSegments(result);

      let handle = null;
      if (result.audio_url) {
        const buffer = await this.fetchAudio(result.audio_url);
        if (token !== this.playToken) return;
        if (buffer) {
          try {
            handle = await this.voice.play(buffer, String(result.response || ""), () => token === this.playToken);
          } catch (error) {
            NH.warn("voice playback failed", error);
          }
        }
      }
      if (token !== this.playToken) return;

      if (!handle && this.game.haruko && this.game.haruko.visible) {
        this.game.haruko.facePlayer();
      }
      this.ui.clearThinking();
      this.ui.setStatus(NH.t("Харуко говорит"), "busy");

      const timeline = buildTimeline(segments, handle ? handle.duration : 0);
      const wallStart = performance.now();
      const clock = () => {
        if (handle) return Math.max(0, handle.time());
        return (performance.now() - wallStart) / 1000;
      };

      for (const item of timeline) {
        while (token === this.playToken && handle && !handle.stopped && clock() < item.start) {
          await nextFrame();
        }
        if (token !== this.playToken || (handle && handle.stopped)) break;

        this.actions.applySegment(item.segment);
        const text = String(item.segment.text);
        const updateCaption = this.showCaption(text);

        while (token === this.playToken && clock() < item.end) {
          if (handle && handle.stopped) break;
          updateCaption(Math.min(1, (clock() - item.start) / Math.max(0.05, item.duration)));
          await nextFrame();
        }
        if (token === this.playToken) this.hideCaption();
        if (token !== this.playToken || (handle && handle.stopped)) break;
      }

      if (token !== this.playToken) return;
      this.hideCaption();
      this.finish(entry);
      this.ui.setBusy(false);
      this.ui.setStatus(NH.t("связь с NeuroMita есть"), "online");
    }

    showCaption(text) {
      this.worldCaption.textContent = text;
      let subtitle = false;
      let progress;
      return (fraction) => {
        const visible = this.positionCaption();
        this.worldCaption.hidden = !visible;
        if (visible && subtitle) {
          this.game.ui.hideSubtitle();
          subtitle = false;
        } else if (!visible && !subtitle) {
          progress = this.game.ui.subtitle(text, { who: NH.t("Харуко"), force: true });
          subtitle = true;
        }
        if (subtitle && typeof progress === "function") progress(fraction);
      };
    }

    positionCaption() {
      const { haruko, zone, engine: { camera } } = this.game;
      if (!haruko?.visible) return false;
      haruko.headPosition(this.captionPoint);
      if (zone?.rayBlocked?.(camera.position, this.captionPoint)) return false;
      this.captionPoint.y += 0.26;
      const { x, y, z } = this.captionScreen.copy(this.captionPoint).project(camera);
      if (z < -1 || z > 1 || Math.abs(x) > 0.76 || Math.abs(y) > 0.82) return false;
      const top = (1 - y) * window.innerHeight / 2;
      if (this.isOpen && top > this.ui.root.offsetTop - 8) return false;
      this.worldCaption.style.left = `${(1 + x) * 50}%`;
      this.worldCaption.style.top = `${top}px`;
      return true;
    }

    hideCaption() {
      this.worldCaption.hidden = true;
      this.game.ui.hideSubtitle();
    }

    async fetchAudio(relative) {
      try {
        const url = this.bridge.audioUrl(relative);
        if (!url) return null;
        const response = await fetch(url, { cache: "no-store", headers: this.bridge.headers(), signal: AbortSignal.timeout(30000) });
        if (!response.ok) throw new Error("HTTP " + response.status);
        return await response.arrayBuffer();
      } catch (error) {
        NH.warn("voiceover download failed", error);
        return null;
      }
    }

    cancelPlayback() {
      this.playToken += 1;
      clearTimeout(this.playWatchdog);
      this.playWatchdog = null;
      this.voice.stop();
      this.setSpeaking(false);
      if (this.playEntry) {
        this.finish(this.playEntry);
        this.playEntry = null;
        this.ui.setBusy(false);
      }
      this.hideCaption();
    }

    finish(entry) {
      clearTimeout(entry.timer);
      this.pending.delete(entry.reqId);
      if (entry.uid) this.byUid.delete(entry.uid);
    }

    describeError(error) {
      const message = String((error && error.message) || error || "");
      if (message.indexOf("python_unavailable") >= 0) {
        return NH.t("Мост запущен, но Python не отвечает на 127.0.0.1:12345. Запустите NeuroMita.");
      }
      if (message.indexOf("bridge_unreachable") >= 0) {
        return NH.t("Мост не запущен. Выполните node bridge/server.js в папке игры.");
      }
      if (message.indexOf("bridge_http") >= 0) {
        return NH.t("Мост вернул ошибку: ") + message;
      }
      return NH.t("Не удалось отправить сообщение: ") + message;
    }
  }

  function installModeHooks(game) {
    const hooks = [
      ["newGame", "story"],
      ["continueGame", "story"],
      ["startChapter", "story"],
      ["toMenu", "menu"],
    ];
    for (const [name, mode] of hooks) {
      const original = game[name];
      if (typeof original !== "function" || original.__neuroharuko) continue;
      const wrapped = function (...args) {
        const app = NH.app;
        if (app) {
          app.close();
          app.cancelPlayback();
          for (const entry of app.pending.values()) app.finish(entry);
          app.bridge.stop();
        }
        NH.mode = mode;
        return original.apply(this, args);
      };
      wrapped.__neuroharuko = true;
      game[name] = wrapped;
    }
  }

  function installChatHotkey(game, app) {
    window.addEventListener("keydown", (event) => {
      if (event.code !== "Tab" && event.code !== "KeyT") return;
      if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      const target = event.target;
      if (target && /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) && event.code !== "Tab") return;
      if (NH.mode !== "sandbox" || !game.inPlay) return;
      if (game.ui.modal) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      if (event.repeat) return;
      if (app.isOpen) app.close();
      else app.open();
    }, true);
  }

  NH.ensureApp = function ensureApp(game) {
    if (NH.app) return NH.app;
    const app = new ChatApp(game);
    NH.app = app;
    app.start();
    installModeHooks(game);
    installChatHotkey(game, app);
    return app;
  };

  NH.onGameReady = function onGameReady(game) {
    NH.ensureApp(game);
  };

  NH.openChat = function openChat() {
    const app = NH.app || NH.ensureApp(NH.game || window.__neuroharukoGame);
    if (app) app.open();
  };

  NH.connectBridge = function connectBridge(token) {
    return NH.app?.bridge.authenticate(String(token || "")) || false;
  };

  NH.openSandbox = async function openSandbox() {
    const game = NH.game || (await NH.waitForGame());
    const app = NH.ensureApp(game);
    app.bridge.authenticate();
    try {
      game.beginPlay();
      await game.enterZone("apartment", { black: false });
      game.resetWorld("ch1");
      game.zone.setMood("day");

      const haruko = game.haruko;
      haruko.outfit("home");
      haruko.setVisible(true);
      haruko.anim.setBase("idle", { fade: 0 });
      haruko.place([0.05, 0, 1.55], 0);
      haruko.express("soft", 0);
      haruko.facePlayer();

      game.player.place([0, 0, 3.55], [0, 1.45, 1.4]);
      game.audio.ambience.set("day");
      game.audio.music.play("cozy", { fade: 3 });
      game.ui.fade(0, 1.2);
      game.setControl(true);
      game.ui.setHud(true);
      game.story.cancel();
      game.ui.hideSubtitle();

      NH.mode = "sandbox";
      game.ui.toast(NH.t("Нажмите Tab, чтобы открыть чат с Харуко"));
    } catch (error) {
      NH.warn("sandbox start failed", error);
    }
  };

  window.__neuroharukoBoot = function boot(game) {
    NH.attachGame(game);
  };

  window.__neuroharukoMenu = function menuEntry(nav, jB, T) {
    if (!nav || nav.querySelector(".mi.nh-sandbox")) return;
    const english = window.__hkLang === "en";
    const item = jB(nav, english ? "AI Sandbox" : "AI-песочница", {
      sub: english ? "chat with Haruko through NeuroMita" : "чат с Харуко через NeuroMita",
      action: () => {
        NH.openSandbox();
      },
    });
    item.classList.add("nh-sandbox");
  };

  NH.ChatApp = ChatApp;
})(window.NeuroHaruko = window.NeuroHaruko || {});

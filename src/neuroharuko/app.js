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
      this.bindTypingFocus();
    }

    bindTypingFocus() {
      const input = this.ui.inputEl;
      input.addEventListener("focus", () => {
        if (this.isOpen) this.game.input.enabled = false;
      });
      input.addEventListener("blur", () => {
        if (this.isOpen) this.game.input.enabled = true;
      });
    }

    start() {
      this.bridge.on("status", (status) => this.onStatus(status));
      this.bridge.on("message", (message) => this.onMessage(message));
      this.bridge.start();
      this.ptt.start();
      this.ui.setStatus(NH.t("проверяем связь…"), "busy");
    }

    onStatus(status) {
      const python = status && status.python;
      if (!python || !python.connected) {
        const reason = python && python.last_error ? " (" + python.last_error + ")" : "";
        this.ui.setStatus(NH.t("Python не подключён") + reason, "offline");
        return;
      }
      this.ui.setStatus(NH.t("связь с NeuroMita есть"), "online");
    }

    open() {
      if (this.isOpen) {
        this.ui.focus();
        return;
      }
      if (this.game.ui.modal) return;
      this.isOpen = true;
      this.ui.show();
      document.body.classList.add("nh-dock-open");
      this.releasePointer();
      this.clearKeys();
      this.previousInputEnabled = this.game.input.enabled !== false;
      this.game.input.enabled = false;
      this.keyGuard = (event) => this.guardKey(event);
      window.addEventListener("keydown", this.keyGuard, true);
      this.ui.scroll();
    }

    close() {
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
      // Игра не должна получать клавиши, пока открыта панель: движение выключено
      // через input.enabled, Escape закрывает панель вместо паузы, а Enter
      // переводит её из просмотра в набор — иначе фокус в поле ввода всегда
      // забирал бы V у голосового ввода.
      if (this.game.ui.modal) return;
      if (event.code === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        this.close();
        return;
      }
      if (event.code === "Enter" && event.target !== this.ui.inputEl) {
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
      const ready = this.bridge.status && this.bridge.status.python;
      if (!ready || !ready.connected) {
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
      const entry = { reqId: reqId, uid: "", status: "", result: null, textShown: false, timer: null };
      this.pending.set(reqId, entry);

      try {
        await this.bridge.send({
          action: "create_task",
          type: "answer",
          character: NH.characterId,
          sender: "Player",
          participants: [NH.characterId],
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

      entry.timer = setTimeout(() => {
        if (entry.textShown) return;
        this.ui.clearThinking();
        this.ui.setBusy(false);
        this.ui.addSystem(NH.t("Python не ответил за 45 секунд. Проверьте модель и подключение игры."));
      }, REPLY_TIMEOUT_MS);
    }

    onMessage(message) {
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

      if (TERMINAL.has(status)) this.complete(entry, body, status);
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
      this.setSpeaking(true);
      return this.playReply(entry).finally(() => this.setSpeaking(false));
    }

    setSpeaking(active) {
      if (this.speaking === active) return;
      this.speaking = active;
      if (!this.bridge.connected) return;
      this.bridge
        .send({ action: "speech_state", active: active, character: NH.characterId })
        .catch(() => {});
    }

    async playReply(entry) {
      const token = ++this.playToken;
      const result = entry.result || {};
      const segments = normalizeSegments(result);

      let handle = null;
      if (result.audio_url) {
        const buffer = await this.fetchAudio(result.audio_url);
        if (token !== this.playToken) return;
        if (buffer) {
          try {
            handle = await this.voice.play(buffer, String(result.response || ""));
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
        const progress = this.game.ui.subtitle(String(item.segment.text), {
          who: NH.t("Харуко"),
          force: true,
        });

        while (token === this.playToken && clock() < item.end) {
          if (handle && handle.stopped) break;
          if (typeof progress === "function") {
            progress(Math.min(1, (clock() - item.start) / Math.max(0.05, item.duration)));
          }
          await nextFrame();
        }
        this.game.ui.hideSubtitle();
        if (token !== this.playToken || (handle && handle.stopped)) break;
      }

      this.game.ui.hideSubtitle();
      if (token !== this.playToken) return;
      this.finish(entry);
      this.ui.setBusy(false);
      this.ui.setStatus(NH.t("связь с NeuroMita есть"), "online");
    }

    async fetchAudio(relative) {
      try {
        const response = await fetch(this.bridge.audioUrl(relative), { cache: "no-store" });
        if (!response.ok) throw new Error("HTTP " + response.status);
        return await response.arrayBuffer();
      } catch (error) {
        NH.warn("voiceover download failed", error);
        return null;
      }
    }

    cancelPlayback() {
      this.playToken += 1;
      this.voice.stop();
      this.game.ui.hideSubtitle();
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
        NH.mode = mode;
        return original.apply(this, args);
      };
      wrapped.__neuroharuko = true;
      game[name] = wrapped;
    }
  }

  function installChatHotkey(game, app) {
    window.addEventListener("keydown", (event) => {
      if (event.code !== "KeyT" || event.repeat) return;
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const target = event.target;
      if (target && /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName)) return;
      if (NH.mode !== "sandbox" || !game.inPlay) return;
      if (game.ui.modal) return;
      event.preventDefault();
      if (app.isOpen) app.close();
      else app.open();
    });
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

  NH.openSandbox = async function openSandbox() {
    const game = NH.game || (await NH.waitForGame());
    NH.ensureApp(game);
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
      game.ui.toast(NH.t("Нажмите T, чтобы написать Харуко"));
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

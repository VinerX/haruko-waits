(function (NH) {
  "use strict";

  const HEARTBEAT_MS = 1000;
  const ACK_TIMEOUT_MS = 5000;
  const RESULT_TIMEOUT_MS = 120000;
  const ERROR_VISIBLE_MS = 5000;

  const ERROR_TEXT = {
    python_unavailable: "Python не подключён",
    bridge_unreachable: "Мост не отвечает",
    input_not_owned: "Управление сейчас у другого клиента игры",
    capture_not_ready: "Микрофон ещё не готов",
    microphone_test: "Идёт проверка микрофона в NeuroMita",
    microphone_disabled: "Микрофон выключен в NeuroMita",
    speech_blocked: "Харуко говорит, попробуйте позже",
    capture_requires_release: "Клавишу нужно отпустить и нажать снова",
    capture_busy: "Запись уже идёт",
    capture_timeout: "Python не подтвердил начало записи",
    recognition_timeout: "Распознавание не ответило за две минуты",
    capture_connection_lost: "Связь с Python оборвалась во время записи",
    capture_cancelled: "Запись отменена",
  };

  class PttController {
    constructor(app) {
      this.app = app;
      this.active = false;
      this.generation = 0;
      this.phase = "idle";
      this.heartbeat = null;
      this.ackTimer = null;
      this.resultTimer = null;
      this.hideTimer = null;
      this.onKeyDown = (event) => this.handleKeyDown(event);
      this.onKeyUp = (event) => this.handleKeyUp(event);
    }

    get game() {
      return this.app.game;
    }

    start() {
      window.addEventListener("keydown", this.onKeyDown, true);
      window.addEventListener("keyup", this.onKeyUp, true);
      window.addEventListener("blur", () => this.cancel());
      document.addEventListener("visibilitychange", () => {
        if (document.hidden) this.cancel();
      });
    }

    handleKeyDown(event) {
      if (event.code !== "KeyV" || event.repeat) return;
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      if (isTypingTarget(event.target)) return;
      if (NH.mode !== "sandbox" || !this.game.inPlay) return;
      if (this.game.ui.modal) return;
      event.preventDefault();
      this.press();
    }

    handleKeyUp(event) {
      if (event.code !== "KeyV" || !this.active) return;
      this.release();
    }

    press() {
      if (this.active) return;
      if (!this.app.bridge.connected) {
        this.showError(NH.t(ERROR_TEXT.python_unavailable));
        return;
      }
      this.active = true;
      this.setPhase("listening");
      this.send(true, false);
      this.heartbeat = setInterval(() => this.send(true, false), HEARTBEAT_MS);
      this.ackTimer = setTimeout(() => {
        this.fail("capture_timeout");
      }, ACK_TIMEOUT_MS);
    }

    release() {
      if (!this.active) return;
      this.active = false;
      this.clearTimers();
      this.setPhase("recognizing");
      this.send(false, false);
      this.resultTimer = setTimeout(() => this.fail("recognition_timeout"), RESULT_TIMEOUT_MS);
    }

    cancel() {
      if (!this.active && this.phase === "idle") return;
      const wasActive = this.active;
      this.active = false;
      this.clearTimers();
      if (wasActive) this.send(false, true);
      this.setPhase("idle");
    }

    send(active, cancelled) {
      this.generation += 1;
      this.app.bridge
        .send({
          action: "asr_ptt_state",
          active: active,
          generation: this.generation,
          cancelled: cancelled,
        })
        .catch((error) => this.failFromError(error));
    }

    handleMessage(message) {
      if (!message || typeof message !== "object") return false;
      if (message.type === "asr_capture_state") {
        this.onCaptureState(message);
        return true;
      }
      if (message.type === "asr_text") {
        this.onText(message);
        return true;
      }
      return false;
    }

    onCaptureState(message) {
      const phase = String(message.phase || "");
      if (phase === "ack") {
        if (message.active === false && message.error) {
          this.fail(String(message.error));
          return;
        }
        if (message.active === true) {
          clearTimeout(this.ackTimer);
          this.ackTimer = null;
          this.setPhase("listening");
        }
        return;
      }
      if (phase === "listening" || phase === "speech") {
        if (this.active) this.setPhase("listening");
        return;
      }
      if (phase === "recognizing") {
        this.setPhase("recognizing");
        return;
      }
      if (phase === "error") {
        this.fail(String(message.error || ""));
        return;
      }
      if (phase === "cancelled" || phase === "idle") {
        if (!this.active && this.phase === "listening") this.setPhase("idle");
      }
    }

    onText(message) {
      const text = String(message.text || "").trim();
      const final = message.final !== false;
      if (!final) return;
      this.clearTimers();
      this.active = false;
      this.setPhase("idle");
      if (!text) {
        this.showError(NH.t("Не удалось разобрать речь"));
        return;
      }
      if (message.autosend === true) {
        this.app.open();
        this.app.send(text);
        return;
      }
      this.app.open();
      this.app.ui.appendDraft(text);
    }

    fail(code) {
      this.clearTimers();
      this.active = false;
      this.showError(NH.t("Голосовой ввод") + ": " + this.describe(code));
    }

    failFromError(error) {
      const message = String((error && error.message) || error || "");
      if (message.indexOf("python_unavailable") >= 0) {
        this.fail("python_unavailable");
        return;
      }
      if (message.indexOf("bridge_unreachable") >= 0) {
        this.fail("bridge_unreachable");
        return;
      }
      this.showError(message);
    }

    describe(code) {
      const key = String(code || "");
      const known = ERROR_TEXT[key];
      if (known) return NH.t(known);
      if (!key) return NH.t("неизвестная ошибка");
      return key;
    }

    showError(text) {
      this.setPhase("error", text);
      clearTimeout(this.hideTimer);
      this.hideTimer = setTimeout(() => this.setPhase("idle"), ERROR_VISIBLE_MS);
    }

    setPhase(phase, label) {
      this.phase = phase;
      if (phase === "idle") {
        this.app.ui.setMic("idle");
        return;
      }
      if (phase === "error") {
        this.app.ui.setMic("error", label);
        return;
      }
      const text = phase === "recognizing" ? NH.t("распознаю…") : NH.t("слушаю…");
      this.app.ui.setMic(phase, text);
    }

    clearTimers() {
      if (this.heartbeat) clearInterval(this.heartbeat);
      if (this.ackTimer) clearTimeout(this.ackTimer);
      if (this.resultTimer) clearTimeout(this.resultTimer);
      this.heartbeat = null;
      this.ackTimer = null;
      this.resultTimer = null;
    }
  }

  function isTypingTarget(target) {
    if (!target) return false;
    const tag = String(target.tagName || "").toUpperCase();
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return true;
    return target.isContentEditable === true;
  }

  NH.PttController = PttController;
})(window.NeuroHaruko = window.NeuroHaruko || {});

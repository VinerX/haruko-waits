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
    wrong_input_mode: "Выберите режим Push-to-talk в NeuroMita",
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
      this.generation = Date.now() * 1000;
      this.capture = null;
      this.phase = "idle";
      this.hideTimer = null;
      this.settings = null;
      this.autoTimer = null;
      this.commandQueue = Promise.resolve();
      this.session = "";
      this.onKeyDown = (event) => this.handleKeyDown(event);
      this.onKeyUp = (event) => this.handleKeyUp(event);
    }

    get game() { return this.app.game; }

    start() {
      window.addEventListener("keydown", this.onKeyDown, true);
      window.addEventListener("keyup", this.onKeyUp, true);
      window.addEventListener("blur", () => this.cancel());
      window.addEventListener("pagehide", () => this.cancel());
      document.addEventListener("visibilitychange", () => {
        if (document.hidden) this.cancel();
      });
    }

    onStatus(status) {
      const session = this.app.bridge.connected ? String(status?.python?.session_id || "") : "";
      if (session === this.session) return;
      this.cancel();
      this.session = session;
      this.settings = null;
      if (session) this.refreshSettings();
    }

    refreshSettings() {
      if (this.session) this.app.bridge.send({ action: "get_settings" }).catch(() => {});
    }

    canCapture() {
      return NH.mode === "sandbox" && this.game.inPlay && !this.game.ui.modal && !document.hidden;
    }

    handleKeyDown(event) {
      if (event.code !== "KeyV" || event.repeat || event.isComposing) return;
      if (event.ctrlKey || event.metaKey || event.altKey || isTypingTarget(event.target)) return;
      if (!this.canCapture()) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      this.press();
    }

    handleKeyUp(event) {
      if (event.code !== "KeyV" || !this.capture?.held) return;
      event.preventDefault();
      this.release();
    }

    press() {
      if (this.capture || !this.canCapture()) return;
      if (!this.app.bridge.connected || !this.session) {
        this.showError(this.describe("python_unavailable"));
        return;
      }
      clearTimeout(this.autoTimer);
      if (this.app.speaking) {
        this.showError(this.describe("speech_blocked"));
        return;
      }
      clearTimeout(this.hideTimer);
      const capture = {
        session: this.session, held: true, first: 0, last: 0,
        id: "", stateRevision: -1, acked: false, heartbeat: null,
        preflight: null, ackTimer: null, resultTimer: null, stopGeneration: 0,
      };
      this.capture = capture;
      this.setPhase("starting");
      if (this.settings?.MIC_ACTIVE === true && this.settings?.ASR_INPUT_MODE === "ptt") {
        this.beginCapture(capture);
      } else {
        capture.preflight = setTimeout(() => this.beginCapture(capture), 750);
      }
      this.refreshSettings();
    }

    beginCapture(capture) {
      if (this.capture !== capture || !capture.held || capture.first) return;
      clearTimeout(capture.preflight);
      if (!this.canCapture() || this.app.speaking) { this.cancel(); return; }
      capture.ackTimer = setTimeout(() => this.fail("capture_timeout", capture), ACK_TIMEOUT_MS);
      this.send(capture, true, false);
      capture.heartbeat = setInterval(() => {
        if (this.capture !== capture) return;
        if (!this.canCapture() || this.app.speaking) this.cancel();
        else this.send(capture, true, false);
      }, HEARTBEAT_MS);
    }

    release() {
      const capture = this.capture;
      if (!capture?.held) return;
      capture.held = false;
      if (!capture.first) { this.cancel(); return; }
      clearInterval(capture.heartbeat);
      this.setPhase("recognizing");
      this.send(capture, false, false);
      capture.resultTimer = setTimeout(() => this.fail("recognition_timeout", capture), RESULT_TIMEOUT_MS);
      // Keep the start ACK deadline even when V was released before the ACK.
    }

    clearCapture(capture, notify) {
      if (this.capture !== capture || !capture) return;
      this.capture = null;
      clearInterval(capture.heartbeat);
      clearTimeout(capture.preflight);
      clearTimeout(capture.ackTimer);
      clearTimeout(capture.resultTimer);
      if (notify && capture.first && this.app.bridge.connected && capture.session === this.session) {
        this.send(capture, false, true);
      }
    }

    cancel() {
      clearTimeout(this.autoTimer);
      this.clearCapture(this.capture, true);
      clearTimeout(this.hideTimer);
      this.setPhase("idle");
    }

    send(capture, active, cancelled) {
      this.generation = Math.max(this.generation + 1, Date.now() * 1000);
      const generation = this.generation;
      if (!capture.first) capture.first = generation;
      capture.last = generation;
      if (!active && !cancelled) capture.stopGeneration = generation;
      this.commandQueue = this.commandQueue.then(() => {
        if (capture.session !== this.session || !this.app.bridge.connected) return;
        if (active && this.capture !== capture) return;
        return this.app.bridge.send({
          action: "asr_ptt_state", active, generation, cancelled,
          expected_session_id: capture.session,
        });
      }).catch((error) => {
        if (this.capture === capture && !cancelled) this.fail(String(error?.message || error), capture);
      });
    }

    handleMessage(message) {
      if (!message || typeof message !== "object") return false;
      if (message.type === "loaded_settings") {
        this.settings = message.body?.settings || null;
        const capture = this.capture;
        if (capture && this.settings?.MIC_ACTIVE === false) this.fail("microphone_disabled", capture);
        else if (capture && this.settings?.ASR_INPUT_MODE && this.settings.ASR_INPUT_MODE !== "ptt") {
          this.fail("wrong_input_mode", capture);
        } else if (capture) this.beginCapture(capture);
        return true;
      }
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

    matches(capture, message) {
      return capture && message.session_id === capture.session &&
        message.press_generation === capture.first &&
        typeof message.capture_id === "string" && message.capture_id.length > 0 &&
        (!capture.id || capture.id === message.capture_id);
    }

    onCaptureState(message) {
      const capture = this.capture;
      if (!capture || message.session_id !== capture.session) return;
      if (message.phase === "ack") {
        const generation = message.command_generation;
        if (!Number.isSafeInteger(generation) || generation < capture.first || generation > capture.last) return;
        const startCommand = !capture.stopGeneration || generation < capture.stopGeneration;
        if (message.accepted === false || (startCommand && message.active !== true && message.error)) {
          if (startCommand || generation === capture.stopGeneration) this.fail(String(message.error || "capture_not_ready"), capture);
          return;
        }
        if (message.accepted === true && message.active === true) {
          capture.acked = true;
          clearTimeout(capture.ackTimer);
          if (this.matches(capture, message)) capture.id = message.capture_id;
          if (capture.held) this.setPhase("listening");
        }
        return;
      }
      if (!this.matches(capture, message)) return;
      if (!Number.isSafeInteger(message.revision) || message.revision <= capture.stateRevision) return;
      capture.id = message.capture_id;
      capture.stateRevision = message.revision;
      if (message.phase === "error") this.fail(String(message.error || "capture_not_ready"), capture);
      else if (message.phase === "completed" && message.error) this.fail(String(message.error), capture);
      else if (message.phase === "cancelled") this.fail("capture_cancelled", capture);
      else if (message.phase === "listening" || message.phase === "speech") {
        if (capture.held && capture.acked) this.setPhase("listening");
      } else if (message.phase === "recognizing" && !capture.held) this.setPhase("recognizing");
      else if (message.phase === "completed" && !message.pending) {
        // No final text (empty capture). Python sends final text before terminal state.
        this.clearCapture(capture, capture.held);
        this.setPhase("idle");
      }
    }

    onText(message) {
      const capture = this.capture;
      if (!this.matches(capture, message) || message.final !== true) return;
      if (!Number.isSafeInteger(message.revision) || message.revision < 0) return;
      const text = String(message.text || "").trim();
      this.clearCapture(capture, capture.held);
      this.setPhase("idle");
      if (!text || !this.canCapture()) return;
      if (!this.app.isOpen) this.app.open();
      const input = this.app.ui.inputEl;
      const hadDraft = Boolean(input.value.trim());
      this.app.ui.appendDraft(text);
      const draft = input.value;
      const delay = Number(message.delay_sec || 0);
      if (message.autosend === true && !hadDraft && Number.isFinite(delay) && delay >= 0 && delay <= 120) {
        this.autoTimer = setTimeout(() => {
          if (this.capture || !this.app.isOpen || !this.canCapture() ||
              this.app.speaking || this.app.ui.busy || document.activeElement === input ||
              input.value !== draft || !this.app.bridge.connected) return;
          this.app.ui.submit();
        }, delay * 1000);
      }
    }

    fail(code, capture = this.capture) {
      if (capture && this.capture !== capture) return;
      this.clearCapture(capture, true);
      this.showError(NH.t("Голосовой ввод") + ": " + this.describe(code));
    }

    describe(code) {
      const key = String(code || "");
      const known = ERROR_TEXT[key];
      return known ? NH.t(known) : key || NH.t("неизвестная ошибка");
    }

    showError(text) {
      clearTimeout(this.hideTimer);
      this.setPhase("error", text);
      this.hideTimer = setTimeout(() => {
        if (!this.capture && this.phase === "error") this.setPhase("idle");
      }, ERROR_VISIBLE_MS);
    }

    setPhase(phase, label) {
      this.phase = phase;
      const text = phase === "starting" ? NH.t("ожидаю подтверждения…") :
        phase === "recognizing" ? NH.t("распознаю…") : NH.t("слушаю…");
      this.app.ui.setMic(phase, phase === "error" ? label : text);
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

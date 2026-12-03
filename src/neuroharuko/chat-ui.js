(function (NH) {
  "use strict";

  function el(tag, className, parent, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  }

  class ChatUI {
    constructor(options) {
      this.onSend = options.onSend;
      this.onClose = options.onClose;
      this.onCharacter = options.onCharacter;
      this.busy = false;
      this.thinking = null;
      this.build();
    }

    build() {
      const dock = el("div", "nh-dock");
      dock.setAttribute("role", "region");
      dock.setAttribute("aria-label", NH.t("Чат с Харуко"));
      dock.hidden = true;
      this.root = dock;

      const head = el("header", "nh-head", dock);
      el("b", "", head, NH.t("Харуко"));
      this.statusEl = el("span", "nh-status", head, NH.t("проверяем связь…"));
      this.statusEl.dataset.state = "offline";
      const characterLabel = el("label", "nh-character", head, "NeuroMita");
      this.characterEl = el("select", "", characterLabel);
      this.characterEl.title = NH.t("Персонаж NeuroMita для ответов и озвучки");
      this.characterEl.addEventListener("change", () => this.onCharacter(this.characterEl.value));
      this.setCharacters([], NH.characterId);
      const prompt = el("button", "nh-prompt", head, NH.t("Промпт"));
      prompt.type = "button";
      prompt.title = NH.t("Скачать промпт Харуко");
      prompt.addEventListener("click", () => {
        const url = URL.createObjectURL(new Blob([NH.characterPrompt + "\n"], { type: "text/plain;charset=utf-8" }));
        const link = el("a");
        link.href = url;
        link.download = "main_template.txt";
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      });

      const close = el("button", "nh-close", head, "✕");
      close.type = "button";
      close.setAttribute("aria-label", NH.t("Закрыть"));
      close.addEventListener("click", () => this.requestClose());

      this.logEl = el("div", "nh-log", dock);
      this.logEl.setAttribute("role", "log");

      const form = el("form", "nh-compose", dock);
      this.inputEl = el("textarea", "nh-input", form);
      this.inputEl.rows = 1;
      this.inputEl.placeholder = NH.t("Сообщение…");
      this.inputEl.setAttribute("aria-label", NH.t("Сообщение Харуко"));
      this.inputEl.title = NH.t("Enter — отправить, Shift+Enter — новая строка");
      this.inputEl.addEventListener("keydown", (event) => this.onInputKey(event));
      this.inputEl.addEventListener("input", () => this.resizeInput());

      this.sendEl = el("button", "nh-send", form, "↑");
      this.sendEl.type = "submit";
      this.sendEl.title = NH.t("Отправить");
      this.sendEl.setAttribute("aria-label", this.sendEl.title);
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        this.submit();
      });

      document.body.appendChild(dock);

      const mic = el("div", "nh-mic-hud");
      mic.hidden = true;
      mic.dataset.state = "idle";
      el("span", "nh-mic-dot", mic);
      this.micLabelEl = el("span", "nh-mic-label", mic);
      mic.setAttribute("role", "status");
      mic.setAttribute("aria-live", "polite");
      this.micEl = mic;
      document.body.appendChild(mic);
    }

    get visible() {
      return !this.root.hidden;
    }

    show() {
      this.root.hidden = false;
    }

    hide() {
      this.root.hidden = true;
    }

    requestClose() {
      if (this.onClose) this.onClose();
    }

    onInputKey(event) {
      if (event.code === "Escape") {
        event.preventDefault();
        this.requestClose();
        return;
      }
      if (event.code === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        this.submit();
      }
    }

    submit() {
      if (this.busy) return;
      const text = this.inputEl.value.trim();
      if (!text) return;
      this.inputEl.value = "";
      this.resizeInput();
      this.scroll();
      this.inputEl.blur();
      this.sendEl.blur();
      if (this.onSend) this.onSend(text);
    }

    resizeInput() {
      this.inputEl.style.height = "auto";
      this.inputEl.style.height = this.inputEl.scrollHeight + "px";
    }

    focus() {
      this.inputEl.focus({ preventScroll: true });
    }

    scroll() {
      this.logEl.scrollTop = this.logEl.scrollHeight;
    }

    addUser(text) {
      const node = el("div", "nh-msg user", this.logEl, text);
      this.scroll();
      return node;
    }

    addReply(text) {
      this.clearThinking();
      const node = el("div", "nh-msg her", this.logEl, text);
      this.scroll();
      return node;
    }

    addSystem(text) {
      const node = el("div", "nh-msg sys", this.logEl, text);
      this.scroll();
      return node;
    }

    showThinking(label) {
      this.clearThinking();
      const node = el("div", "nh-msg sys pending", this.logEl);
      node.appendChild(document.createTextNode(label || NH.t("Харуко печатает")));
      const dots = el("span", "nh-dots", node);
      el("i", "", dots);
      el("i", "", dots);
      el("i", "", dots);
      this.thinking = node;
      this.scroll();
    }

    clearThinking() {
      if (!this.thinking) return;
      this.thinking.remove();
      this.thinking = null;
    }

    setStatus(text, state) {
      this.statusEl.textContent = text;
      this.statusEl.dataset.state = state || "offline";
    }

    setBusy(busy) {
      this.busy = Boolean(busy);
      this.sendEl.disabled = this.busy;
    }

    setCharacters(ids, selected) {
      this.characterEl.replaceChildren();
      for (const id of ids.length ? ids : [selected]) {
        el("option", "", this.characterEl, id).value = id;
      }
      this.characterEl.value = selected;
      this.characterEl.disabled = ids.length === 0;
    }

    setMic(state, label) {
      if (!state || state === "idle") {
        this.micEl.hidden = true;
        this.micEl.dataset.state = "idle";
        this.micLabelEl.textContent = "";
        return;
      }
      this.micEl.hidden = false;
      this.micEl.dataset.state = state;
      this.micLabelEl.textContent = label || "";
    }

    appendDraft(text) {
      const value = String(text || "").trim();
      if (!value) return;
      const current = this.inputEl.value.trim();
      this.inputEl.value = current ? current + " " + value : value;
      this.resizeInput();
      this.scroll();
    }
  }

  NH.ChatUI = ChatUI;
})(window.NeuroHaruko = window.NeuroHaruko || {});


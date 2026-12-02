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
      this.busy = false;
      this.thinking = null;
      this.build();
    }

    build() {
      const chat = el("div", "nh-chat");
      chat.setAttribute("role", "dialog");
      chat.setAttribute("aria-label", NH.t("Чат с Харуко"));
      this.root = chat;

      const head = el("header", "nh-head", chat);
      const title = el("div", "", head);
      el("b", "", title, NH.t("Харуко"));
      this.statusEl = el("span", "nh-status", title, NH.t("проверяем связь…"));
      this.statusEl.dataset.state = "offline";

      const close = el("button", "nh-close", head, "✕");
      close.type = "button";
      close.setAttribute("aria-label", NH.t("Закрыть"));
      close.addEventListener("click", () => this.requestClose());

      this.logEl = el("div", "nh-log", chat);
      this.logEl.setAttribute("aria-live", "polite");

      const form = el("form", "nh-compose", chat);
      this.inputEl = el("textarea", "nh-input", form);
      this.inputEl.rows = 1;
      this.inputEl.placeholder = NH.t("Написать Харуко… Enter — отправить, Esc — закрыть");
      this.inputEl.addEventListener("keydown", (event) => this.onInputKey(event));
      this.inputEl.addEventListener("input", () => this.resizeInput());

      this.sendEl = el("button", "nh-send", form, NH.t("Отправить"));
      this.sendEl.type = "submit";
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        this.submit();
      });

      el("div", "nh-hint", chat, NH.t("Ответ приходит из NeuroMita через локальный мост"));
    }

    requestClose() {
      if (this.onClose) this.onClose();
    }

    onInputKey(event) {
      event.stopPropagation();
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
      if (this.onSend) this.onSend(text);
    }

    resizeInput() {
      this.inputEl.style.height = "auto";
      this.inputEl.style.height = Math.min(this.inputEl.scrollHeight, 240) + "px";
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
      this.inputEl.disabled = this.busy;
      if (!this.busy) this.focus();
    }
  }

  NH.ChatUI = ChatUI;
})(window.NeuroHaruko = window.NeuroHaruko || {});

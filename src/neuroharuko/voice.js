(function (NH) {
  "use strict";

  const MAX_DYNAMIC_LINES = 48;

  class VoicePlayer {
    constructor(game) {
      this.game = game;
      this.counter = 0;
      this.headPoint = game.engine.camera.position.clone();
    }

    get audio() {
      return this.game.audio;
    }

    ensureChannel() {
      const audio = this.audio;
      if (!audio) return null;
      audio.manifests = audio.manifests || {};
      audio.manifests.ru = audio.manifests.ru || {};
      audio.manifests.ru.lines = audio.manifests.ru.lines || {};
      audio.buffers = audio.buffers || new Map();
      audio.dynamicLines = audio.dynamicLines || {};
      return audio;
    }

    prune(audio) {
      const keys = Object.keys(audio.dynamicLines);
      for (const key of keys.slice(0, Math.max(0, keys.length - MAX_DYNAMIC_LINES))) {
        delete audio.dynamicLines[key];
        delete audio.manifests.ru.lines[key];
        audio.buffers.delete("ru:" + key);
      }
    }

    async decode(arrayBuffer) {
      const audio = this.ensureChannel();
      if (!audio || !audio.ctx) return null;
      if (audio.ctx.state === "suspended") {
        try {
          await audio.ctx.resume();
        } catch {}
      }
      return audio.ctx.decodeAudioData(arrayBuffer.slice(0));
    }

    async play(arrayBuffer, text, isCurrent = () => true) {
      const audio = this.ensureChannel();
      if (!audio || !audio.ctx) return null;
      const buffer = await this.decode(arrayBuffer);
      if (!buffer || !isCurrent()) return null;

      audio.stopVoice();
      const key = "__nh_" + Date.now() + "_" + ++this.counter;
      audio.manifests.ru.lines[key] = { hash: "dynamic" };
      audio.buffers.set("ru:" + key, Promise.resolve(buffer));
      audio.dynamicLines[key] = [text, "", ""];
      this.prune(audio);

      const position = () => this.game.haruko.headPosition(this.headPoint);
      try {
        const handle = await audio.speak(key, { position: position });
        if (!isCurrent()) {
          if (handle && audio.current === handle) audio.stopVoice();
          return null;
        }
        if (handle) return handle;
      } catch (error) {
        NH.warn("native dynamic speak failed, playing raw audio", error);
      }
      return isCurrent() ? this.playRaw(buffer) : null;
    }

    playRaw(buffer) {
      const audio = this.audio;
      const context = audio.ctx;
      const source = context.createBufferSource();
      source.buffer = buffer;
      const gain = context.createGain();
      gain.gain.value = 1;
      source.connect(gain);
      gain.connect(audio.voiceIn || audio.master || context.destination);

      const startTime = context.currentTime + 0.03;
      const samples = buffer.getChannelData(0);
      const sampleRate = buffer.sampleRate;
      const handle = {
        id: "nh_raw",
        stopped: false,
        duration: buffer.duration,
        src: source,
        nodes: [source, gain],
        update: () => {},
        time: () => context.currentTime - startTime,
        visemes: () => {
          const time = context.currentTime - startTime;
          if (handle.stopped || time < 0 || time >= buffer.duration) return null;
          const end = Math.min(samples.length, Math.floor(time * sampleRate) + 1);
          const start = Math.max(0, end - Math.floor(sampleRate * 0.025));
          let sum = 0;
          let count = 0;
          for (let i = start; i < end; i += 8) {
            sum += samples[i] ** 2;
            count += 1;
          }
          return { A: Math.min(1, Math.sqrt(sum / Math.max(1, count)) * 3) };
        },
        finished: () => handle.stopped || context.currentTime - startTime >= buffer.duration,
      };

      source.start(startTime);
      audio.current = handle;
      audio.duck(true);
      return handle;
    }

    stop() {
      if (this.audio) this.audio.stopVoice();
    }
  }

  NH.VoicePlayer = VoicePlayer;
})(window.NeuroHaruko = window.NeuroHaruko || {});

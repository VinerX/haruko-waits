(function (NH) {
  "use strict";

  const EMOTION_IDS = new Set(NH.Prompt.EMOTIONS.map(([id]) => id));
  const GESTURE_IDS = new Set(NH.Prompt.GESTURES.map(([id]) => id));
  const POSE_IDS = new Set(NH.Prompt.POSES.map(([id]) => id));

  function pick(values, allowed) {
    if (!Array.isArray(values)) return [];
    const result = [];
    for (const value of values) {
      const id = String(value || "").trim();
      if (!id) continue;
      if (!allowed.has(id)) {
        NH.warn(`unknown animation id ignored: ${id}`);
        continue;
      }
      if (!result.includes(id)) result.push(id);
    }
    return result;
  }

  class ActionDispatcher {
    constructor(game) {
      this.game = game;
    }

    applySegment(segment) {
      const haruko = this.game.haruko;
      if (!haruko || !haruko.visible) return;

      const poses = pick(segment.idle_animations, POSE_IDS);
      if (poses.length) {
        haruko.anim.setBase(poses[0], { fade: 0.8 });
      }

      const emotions = pick(segment.emotions, EMOTION_IDS);
      if (emotions.length) {
        haruko.express(emotions[0], 0.35);
      }

      for (const gesture of pick(segment.animations, GESTURE_IDS)) {
        haruko.gesture(gesture);
      }
    }

    idlePose() {
      const haruko = this.game.haruko;
      if (haruko && haruko.visible) haruko.anim.setBase("idle", { fade: 0.6 });
    }
  }

  NH.ActionDispatcher = ActionDispatcher;
})(window.NeuroHaruko = window.NeuroHaruko || {});

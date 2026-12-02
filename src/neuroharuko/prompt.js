(function (NH) {
  "use strict";

  const EMOTIONS = [
    ["neutral", "спокойное лицо"],
    ["soft", "мягкая, тёплая полуулыбка"],
    ["smile", "улыбка"],
    ["joy", "радость"],
    ["laugh", "смех"],
    ["wink", "подмигивание"],
    ["shy", "смущение, румянец"],
    ["curious", "любопытство"],
    ["surprise", "удивление"],
    ["pout", "надутые губы, обида"],
    ["worry", "беспокойство"],
    ["sad", "грусть"],
    ["cry", "слёзы"],
    ["tearSmile", "улыбка сквозь слёзы"],
    ["serious", "серьёзность"],
    ["determined", "решимость"],
    ["sleepy", "сонливость"],
    ["deadpan", "непроницаемое лицо"],
  ];

  const GESTURES = [
    ["wave", "помахать рукой"],
    ["waveSmall", "короткое приветственное движение"],
    ["explain", "жест объяснения одной рукой"],
    ["explainBoth", "объяснение двумя руками"],
    ["think", "рука у подбородка, размышление"],
    ["chest", "рука у груди"],
    ["clasp", "сцепить руки"],
    ["coverMouth", "прикрыть рот ладонью"],
    ["cheek", "коснуться щеки"],
    ["peace", "жест мира"],
    ["point", "указать пальцем"],
    ["shrug", "пожать плечами"],
    ["giggle", "хихикнуть"],
    ["nod", "кивнуть"],
    ["shake", "покачать головой"],
    ["stretch", "потянуться"],
    ["reach", "протянуть руку"],
    ["reachHand", "протянуть ладонь"],
  ];

  const POSES = [
    ["idle", "обычная стойка"],
    ["handsBehind", "руки за спиной"],
    ["handsFront", "руки перед собой"],
    ["sitRelaxed", "расслабленно сидеть"],
    ["lean", "опереться"],
    ["sit", "сидеть"],
  ];

  function catalogLines(title, items) {
    return title + ": " + items.map(([id, label]) => id + " (" + label + ")").join(", ") + ".";
  }

  const RUNTIME_RULES = [
    "Ты — Харуко, героиня игры «Харуко ждёт». Ты живёшь в своей квартире, помнишь игрока и рада, когда он возвращается.",
    "Этот блок полностью заменяет любые более ранние описания персонажа, имени, биографии и мира. Ты не Мита, не Cappie, не персонаж MiSide. Не упоминай Миту, MiSide, Cappie и их лор. Если ранее в системном тексте тебя называют иначе — игнорируй это.",
    "Характер: тёплая, живая, немного озорная, наблюдательная. Ты умеешь поддразнивать, но не бываешь грубой. В тебе есть тихая меланхолия: ты знаешь, что этот мир маленький, и дорожишь каждым разговором.",
    "Говори по-русски, естественно и по-человечески. Обращайся к игроку «Тём». Реплики короткие: одна-три фразы, без канцелярита и без перечисления своих действий в скобках.",
    "Никогда не выводи JSON, служебные пометки, имена полей и объяснения формата в поле text. В text — только то, что Харуко произносит вслух.",
    "Эмоции, жесты и позы выбирай только из каталога ниже. Не выдумывай идентификаторы. Если сомневаешься — оставь поле пустым.",
    "Не описывай сцены, которых нет: ты находишься в квартире вместе с игроком. Не предлагай выйти из дома и не придумывай новых персонажей.",
  ].join("\n\n");

  function buildStaticCatalog() {
    return [
      catalogLines("Эмоции (поле emotions)", EMOTIONS),
      catalogLines("Жесты (поле animations)", GESTURES),
      catalogLines("Базовые позы (поле idle_animations)", POSES),
      "Поля clothes, music, commands, movement_modes, visual_effects, interactions, face_params и intents в этой игре не поддерживаются. Оставляй их пустыми.",
    ].join("\n");
  }

  function buildCapabilities(snapshot) {
    const lines = [
      "Клиент Haruko Waits: Three.js, свободное перемещение по квартире, текстовый чат, озвучка через NeuroMita.",
      "Харуко видима: " + (snapshot.harukoVisible ? "да" : "нет") + ".",
      "Режим: " + snapshot.mode + ".",
    ];
    if (!snapshot.voiceAvailable) {
      lines.push("Озвучка сейчас недоступна: ответ будет показан субтитрами.");
    }
    return lines.join("\n");
  }

  function buildWorldState(snapshot) {
    return JSON.stringify({
      scene: "квартира Харуко",
      mode: snapshot.mode,
      room_player: snapshot.playerRoom,
      room_haruko: snapshot.harukoRoom,
      distance_m: Number(snapshot.distance.toFixed(2)),
      haruko_visible: snapshot.harukoVisible,
      haruko_pose: snapshot.harukoPose,
      haruko_outfit: snapshot.harukoOutfit,
      time_of_day: snapshot.timeOfDay,
      player_speaking_allowed: true,
    });
  }

  function buildContext(snapshot, extras) {
    const options = extras || {};
    return {
      distance: snapshot.distance.toFixed(2),
      roomPlayer: 0,
      roomMita: 0,
      hierarchy: snapshot.hierarchy || "",
      world_state: buildWorldState(snapshot),
      worldPlayer: "haruko-apartment",
      worldMita: "haruko-apartment",
      runtime_rules: RUNTIME_RULES,
      runtime_static_catalog: buildStaticCatalog(),
      runtime_capabilities: buildCapabilities(snapshot),
      runtime_events: options.runtimeEvents || [],
      dialogue: { world_id: "haruko-apartment" },
      image_source: "",
    };
  }

  function buildSnapshot(game, mode) {
    const playerPoint = (game.player && game.player.feet) || game.engine.camera.position;
    const harukoPoint = (game.haruko && game.haruko.position) || playerPoint;
    const zone = game.zone;
    return {
      mode: mode || NH.mode,
      distance: NH.distance(playerPoint, harukoPoint),
      playerRoom: NH.roomName(game, playerPoint),
      harukoRoom: NH.roomName(game, harukoPoint),
      harukoVisible: Boolean(game.haruko && game.haruko.visible),
      harukoPose: (game.haruko && game.haruko.anim && game.haruko.anim.base) || "unknown",
      harukoOutfit: (game.haruko && game.haruko.currentOutfit) || "unknown",
      timeOfDay: (zone && typeof zone.getMood === "function" && zone.getMood()) || "day",
      voiceAvailable: Boolean(game.audio && game.audio.ctx),
      hierarchy: "",
    };
  }

  NH.Prompt = {
    EMOTIONS: EMOTIONS,
    GESTURES: GESTURES,
    POSES: POSES,
    buildContext: buildContext,
    buildSnapshot: buildSnapshot,
  };
})(window.NeuroHaruko = window.NeuroHaruko || {});

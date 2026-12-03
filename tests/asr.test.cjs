
async function run(source) {
  function assert(value, name) { if (!value) throw new Error(name); }
  let next = 0;
  const timers = new Map(), sent = [], drafts = [];
  const schedule = (fn, ms) => { timers.set(++next, {fn, ms}); return next; };
  const clear = id => timers.delete(id);
  const fire = ms => { for (const [id,t] of [...timers]) if (t.ms === ms && timers.delete(id)) t.fn(); };
  const window = {NeuroHaruko: {mode:"sandbox", t:s=>s}};
  const document = {hidden:false, activeElement:null};
  new Function("window","document","setTimeout","clearTimeout","setInterval","clearInterval",source)(window,document,schedule,clear,schedule,clear);
  const NH = window.NeuroHaruko;
  const input = {value:""};
  const app = {game:{inPlay:true,ui:{}}, bridge:{connected:true,send: async p=>{sent.push(p)}},
    ui:{setMic(){}, inputEl:input, appendDraft(t){drafts.push(t);input.value=t}, submit(){drafts.push("SUBMIT")}},
    isOpen:true, open(){this.isOpen=true}, speaking:false};
  const p = new NH.PttController(app);
  p.onStatus({python:{session_id:"s1"}});
  const settings = (MIC_ACTIVE, ASR_INPUT_MODE="ptt") => p.handleMessage({type:"loaded_settings",body:{settings:{MIC_ACTIVE,ASR_INPUT_MODE}}});
  const flush = async()=>{for(let i=0;i<20;i++) await Promise.resolve()};
  const ack = (generation, active=true, accepted=true, error="")=>p.handleMessage({type:"asr_capture_state",session_id:"s1",phase:"ack",command_generation:generation,active,accepted,error});
  const status = (g, phase, revision)=>p.handleMessage({type:"asr_capture_state",session_id:"s1",press_generation:g,capture_id:"0:"+g,phase,revision,pending:0});
  const final = (g,text,session="s1",extra={})=>p.handleMessage({type:"asr_text",session_id:session,press_generation:g,capture_id:"0:"+g,revision:2,final:true,text,...extra});
  p.press(); settings(false); await flush();
  assert(p.phase==="error" && !sent.some(x=>x.action==="asr_ptt_state"),"disabled mic must not start capture");
  p.press(); settings(true,"radio"); await flush();
  assert(p.phase==="error" && !sent.some(x=>x.action==="asr_ptt_state"),"wrong mode must not start capture");
  p.press(); settings(true); await flush();
  let first=p.capture.first;
  p.release(); await flush();
  assert(p.phase==="recognizing" && [...timers.values()].some(t=>t.ms===5000),"release before ACK keeps timeout");
  ack(first);
  assert(p.phase==="recognizing" && ![...timers.values()].some(t=>t.ms===5000),"late ACK must not restore listening");
  status(first,"recognizing",500);
  final(first,"correct","other"); assert(drafts.length===0,"foreign session discarded");
  final(first-1,"stale"); assert(drafts.length===0,"stale press discarded");
  final(first,"correct"); final(first,"duplicate");
  assert(drafts.join(",")==="correct" && p.phase==="idle","text revisions are independent; duplicate discarded");
  p.press(); settings(true); await flush(); first=p.capture.first;
  p.release(); await flush(); fire(5000); await flush();
  assert(p.phase==="error" && sent.at(-1).cancelled===true,"missing ACK triggers cancellation after release");
  final(first,"late"); assert(drafts.length===1,"late cancelled text discarded");
  p.press(); settings(true); await flush(); first=p.capture.first;
  ack(first); p.release(); await flush(); status(first,"completed",501);
  assert(p.phase==="idle","empty completed capture clears timers");
  p.press(); settings(true); await flush(); first=p.capture.first;
  ack(first,true); p.cancel(); await flush();
  assert(sent.at(-1).cancelled===true && p.phase==="idle","cancel releases capture");
  input.value="";
  p.press(); settings(true); await flush(); first=p.capture.first;
  ack(first); p.release(); await flush(); final(first,"auto","s1",{autosend:true,delay_sec:1});
  input.value="edited"; fire(1000);
  assert(!drafts.includes("SUBMIT"),"manual draft edit prevents autosend");
  return "7 PTT scenario groups passed";
}

const fs = require("node:fs");
const path = require("node:path");
run(fs.readFileSync(path.join(__dirname, "../src/neuroharuko/asr.js"), "utf8")).then(console.log, error => { console.error(error); process.exitCode = 1; });

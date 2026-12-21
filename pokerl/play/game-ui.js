import { Battle3D } from "./battle3d.js";
import { BattleDirector } from "./battle-director.js";


/* ============================================================
   CONSTANTS
   ============================================================ */

const COLORS = {
  Normal:"#8f8f84",
  Fire:"#d8572a",
  Water:"#3c7dd9",
  Grass:"#4e9f4a",
  Electric:"#c9a114",
  Rock:"#8e7a55",
  Ice:"#4fb0c4",
  Steel:"#7d899a",
  Psychic:"#c75a9b",
  Ghost:"#6c5b9e"
};


const AGENT_INFO = {
  random:
    "No strategy · baseline",

  greedy:
    "Immediate damage strategy",

  "type-aware":
    "Matchup-aware strategy",

  mcts:
    "Search-based planning"
};


const PYODIDE =
  "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";


const STORAGE_KEY =
  "pokerl_games";


/* ============================================================
   STATE
   ============================================================ */

let battle3d = null;

let director = null;

let game = null;

let busy = false;

let backend = "server";

let pyHandle = null;


/* ============================================================
   DOM HELPERS
   ============================================================ */

const $ = id =>
  document.getElementById(id);


const el = (
  tag,
  props = {},
  ...children
) => {

  const element =
    Object.assign(
      document.createElement(tag),
      props
    );

  children.forEach(child => {
    element.append(child);
  });

  return element;
};


/* ============================================================
   UTILITY
   ============================================================ */

function wait(ms){
  return new Promise(resolve => {
    setTimeout(resolve,ms);
  });
}


function setBusy(value){
  busy = value;

  if(game){
    renderMoves(game);
  }
}


/* ============================================================
   THREE.JS
   ============================================================ */

function start3D(){

  const container =
    $("battle3d");


  if(!container){
    throw new Error(
      "3D battle container not found."
    );
  }


  if(battle3d){
    battle3d.destroy();
  }


  battle3d =
    new Battle3D(
      container
    );


  director =
    new BattleDirector({

      battle3d,

      renderState:
        (
          state,
          options={}
        ) => {

          render(
            state,
            options
          );
        },

      showMessage:
        message => {

          showMessage(
            message
          );
        }
    });
}


/* ============================================================
   API
   ============================================================ */

async function api(
  path,
  body
){

  if(
    backend === "static"
  ){

    const response =
      JSON.parse(
        pyHandle(
          path,
          JSON.stringify(body)
        )
      );


    if(
      response.status !== 200
    ){

      throw new Error(
        response.body.error
      );
    }


    return response.body;
  }


  const response =
    await fetch(
      path,
      {
        method:"POST",

        headers:{
          "Content-Type":
            "application/json"
        },

        body:
          JSON.stringify(body)
      }
    );


  const json =
    await response.json();


  if(
    !response.ok
  ){

    throw new Error(
      json.error
    );
  }


  return json;
}


/* ============================================================
   PYODIDE
   ============================================================ */

function showMessage(text){

  $("log").replaceChildren(
    el(
      "p",
      {
        textContent:text
      }
    )
  );
}


async function bootStatic(){

  $("boot-status").textContent =
    "Loading the Python battle engine in your browser. " +
    "The first visit downloads approximately 10 MB.";


  await new Promise(
    (
      resolve,
      reject
    ) => {

      const script =
        el(
          "script",
          {
            src:
              PYODIDE +
              "pyodide.js",

            onload:
              resolve,

            onerror:
              () => reject(
                new Error(
                  "Could not load Pyodide from the CDN."
                )
              )
          }
        );


      document.head.append(
        script
      );
    }
  );


  const py =
    await loadPyodide({
      indexURL:
        PYODIDE
    });


  const zip =
    await fetch(
      "pokerl.zip"
    );


  if(
    !zip.ok
  ){

    throw new Error(
      "pokerl.zip not found. " +
      "Serve the built site directory over HTTP."
    );
  }


  py.unpackArchive(
    await zip.arrayBuffer(),
    "zip"
  );


  py.runPython(
    "from pokerl.play.game import handle_json"
  );


  const handler =
    py.globals.get(
      "handle_json"
    );


  pyHandle =
    (
      path,
      body
    ) =>
      handler(
        path,
        body
      );


  $("boot-status").textContent =
    "";


  return JSON.parse(
    pyHandle(
      "api/opponents",
      "{}"
    )
  ).body;
}


/* ============================================================
   HUMAN GAME STORAGE
   ============================================================ */

function saved(){

  try{

    return JSON.parse(
      localStorage.getItem(
        STORAGE_KEY
      ) || "[]"
    );

  }catch{

    return [];
  }
}


function keep(state){

  try{

    const games =
      saved();


    if(
      !games.some(
        record =>
          record.ts ===
          state.record.ts
      )
    ){

      games.push(
        state.record
      );


      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(games)
      );
    }

  }catch{
    /*
     * Storage should never break gameplay.
     */
  }
}


function download(){

  const text =
    saved()
      .map(record =>
        JSON.stringify(
          record
        )
      )
      .join("\n");


  const url =
    URL.createObjectURL(
      new Blob(
        [text],
        {
          type:
            "application/jsonl"
        }
      )
    );


  const anchor =
    el(
      "a",
      {
        href:url,

        download:
          "pokerl_human_games.jsonl"
      }
    );


  anchor.click();


  URL.revokeObjectURL(
    url
  );
}


/* ============================================================
   AGENT INFORMATION
   ============================================================ */

function updateAgentSummary(){

  const selected =
    $("opp").value;


  $("agent-summary").textContent =
    AGENT_INFO[selected] ||
    "AI battle agent";
}


/* ============================================================
   CREATURE HUD
   ============================================================ */

function plate(
  creature,
  box,
  extra=null
){

  box.replaceChildren();


  const tag =
    el(
      "span",
      {
        className:"tag",

        textContent:
          creature.type
      }
    );


  tag.style.background =
    COLORS[creature.type] ||
    "#777";


  const nameRow =
    el(
      "div",
      {
        className:
          "name-row"
      },

      el(
        "span",
        {
          className:"name",

          textContent:
            creature.name
        }
      ),

      tag
    );


  const status =
    [
      creature.poisoned
        ? "Poisoned"
        : null,

      creature.atk_stage
        ? `Attack ${
            creature.atk_stage > 0
              ? "+"
              : ""
          }${creature.atk_stage}`
        : null
    ]
    .filter(Boolean)
    .join(", ") ||
    "Healthy";


  const statusLine =
    el(
      "div",
      {
        className:"sub",

        textContent:
          `${status} · Speed ${creature.speed}`
      }
    );


  const fraction =
    Math.max(
      0,
      Math.min(
        1,
        creature.max_hp
          ? creature.hp /
            creature.max_hp
          : 0
      )
    );


  const bar =
    el(
      "div",
      {
        className:"bar"
      },

      el("i")
    );


  bar.firstChild.style.width =
    `${fraction * 100}%`;


  bar.firstChild.style.background =
    fraction > .5
      ? "var(--green)"
      : fraction > .2
        ? "var(--yellow)"
        : "var(--red)";


  const hpRow =
    el(
      "div",
      {
        className:
          "hp-row"
      },

      el(
        "span",
        {
          className:
            "hp-label",

          textContent:
            "HP"
        }
      ),

      bar,

      el(
        "span",
        {
          className:"hp",

          textContent:
            `${creature.hp} / ${creature.max_hp}`
        }
      )
    );


  box.append(
    nameRow,
    statusLine,
    hpRow
  );


  if(extra){
    box.append(
      extra
    );
  }
}


/* ============================================================
   MOVE BUTTONS
   ============================================================ */

function renderMoves(state){

  const container =
    $("moves");


  container.replaceChildren();


  state.you.moves.forEach(
    (
      move,
      index
    ) => {

      const button =
        el(
          "button",
          {
            className:"mv",

            disabled:
              !move.legal ||
              state.done ||
              busy ||
              director?.running,

            type:
              "button"
          }
        );


      button.style.setProperty(
        "--c",
        COLORS[move.type] ||
        "#777"
      );


      const top =
        el(
          "div",
          {
            className:
              "mv-top"
          },

          el(
            "b",
            {
              textContent:
                move.name
            }
          ),

          el(
            "span",
            {
              className:
                "mv-type",

              textContent:
                move.type
            }
          )
        );


      const description =
        move.text
          .split(" — ")
          .slice(1)
          .join(" — ") +

        (
          move.pp !== null
            ? ` · ${move.pp} PP`
            : ""
        );


      button.append(
        top,

        el(
          "span",
          {
            className:
              "mv-desc",

            textContent:
              description
          }
        )
      );


      if(
        $("hints").checked &&
        move.eff !== null
      ){

        let hint;


        if(
          move.eff === 0
        ){

          hint =
            "No effect";

        }else if(
          move.eff > 1
        ){

          hint =
            `Super effective ×${move.eff}`;

        }else if(
          move.eff < 1
        ){

          hint =
            `Not very effective ×${move.eff}`;

        }else{

          hint =
            `Effectiveness ×${move.eff}`;
        }


        button.append(
          el(
            "span",
            {
              className:
                "eff",

              textContent:
                hint
            }
          )
        );
      }


      button.onclick =
        () =>
          play(index);


      container.append(
        button
      );
    }
  );
}


/* ============================================================
   EVENT LOG
   ============================================================ */

function renderEvents(state){

  const log =
    $("log");


  log.replaceChildren();


  const events =
    state.events || [];


  if(
    !events.length
  ){

    log.append(
      el(
        "p",
        {
          textContent:
            "Choose a move to begin the turn."
        }
      )
    );


    return;
  }


  events.forEach(
    text => {

      log.append(
        el(
          "p",
          {
            textContent:text
          }
        )
      );
    }
  );
}


/* ============================================================
   GAME STATE RENDER
   ============================================================ */

function render(
  state,
  options={}
){

  game =
    state;


  /*
   * Battle3D owns its model-loading state.
   */
  if(
    battle3d &&
    state.you
  ){

    battle3d.setPlayerCreature(
      state.you.name
    );
    if (state.opp) battle3d.setOpponentCreature(state.opp.name);
  }


  updateAgentSummary();


  const known =
    state.opp.known.length

      ? "Seen: " +
        state.opp.known.join(", ") +

        (
          state.opp.unknown
            ? ` · ${state.opp.unknown} unseen`
            : ""
        )

      : `${state.opp.unknown} moves unseen`;


  plate(
    state.opp,
    $("opp-plate"),

    el(
      "div",
      {
        className:"sub",
        textContent:known
      }
    )
  );


  plate(
    state.you,
    $("you-plate")
  );


  renderMoves(
    state
  );


  if(
    !options.preserveEvents
  ){

    renderEvents(
      state
    );
  }


  $("end").hidden =
    !state.done;


  if(
    state.done &&
    backend === "static" &&
    state.record
  ){

    keep(
      state
    );


    $("dl").hidden =
      false;
  }


  if(
    state.done
  ){

    if(
      state.result === "you"
    ){

      $("end-text").textContent =
        `You defeated the ${$("opp").value} agent.`;

      $("arena-label").textContent =
        "Victory";

    }else if(
      state.result === "opponent"
    ){

      $("end-text").textContent =
        `The ${$("opp").value} agent won this battle.`;

      $("arena-label").textContent =
        "Defeat";

    }else{

      $("end-text").textContent =
        "The battle ended in a draw.";

      $("arena-label").textContent =
        "Draw";
    }

  }else{

    $("arena-label").textContent =
      `Human vs ${$("opp").value}`;
  }
}


/* ============================================================
   TURN
   ============================================================ */

async function play(index){

  if(
    busy ||
    !game ||
    game.done ||
    director?.running
  ){
    return;
  }


  const previousState =
    game;


  const move =
    previousState.you.moves[
      index
    ];


  setBusy(
    true
  );


  showMessage(
    `${previousState.you.name} is preparing ${move.name}…`
  );


  try{

    /*
     * Python resolves the authoritative turn.
     *
     * We intentionally DO NOT render it immediately.
     */
    const nextState =
      await api(
        "api/move",
        {
          id:
            previousState.id,

          move:
            index
        }
      );


    /*
     * Animation director controls when the resulting
     * state becomes visible.
     */
    await director.playTurn({
      previousState,
      nextState,
      move
    });


    game =
      nextState;


  }catch(error){

    console.error(
      error
    );


    showMessage(
      error.message
    );


    /*
     * Restore previous authoritative state.
     */
    render(
      previousState,
      {
        preserveEvents:true
      }
    );

  }finally{

    setBusy(
      false
    );
  }
}


/* ============================================================
   NEW BATTLE
   ============================================================ */

async function start(){

  if(
    busy ||
    director?.running
  ){
    return;
  }


  setBusy(
    true
  );


  showMessage(
    "Preparing a new battle…"
  );


  try{

    const state =
      await api(
        "api/new",
        {
          opponent:
            $("opp").value
        }
      );


    render(
      state
    );


  }catch(error){

    console.error(
      error
    );


    showMessage(
      error.message
    );


  }finally{

    setBusy(
      false
    );
  }
}


/* ============================================================
   INITIALIZATION
   ============================================================ */

async function initialize(){

  let names;


  try{

    const response =
      await fetch(
        "api/opponents"
      );


    if(
      !response.ok
    ){

      throw new Error(
        "Server API unavailable."
      );
    }


    names =
      await response.json();


  }catch{

    try{

      backend =
        "static";


      names =
        await bootStatic();


    }catch(error){

      $("boot-status").textContent =
        "";


      showMessage(
        "Could not start: " +
        error.message
      );


      return;
    }
  }


  names.forEach(
    name => {

      $("opp").append(
        el(
          "option",
          {
            value:name,

            textContent:
              name
                .split("-")
                .map(
                  part =>
                    part
                      .charAt(0)
                      .toUpperCase() +
                    part.slice(1)
                )
                .join(" "),

            selected:
              name ===
              "type-aware"
          }
        )
      );
    }
  );


  $("new").onclick =
    start;


  $("again").onclick =
    start;


  $("dl").onclick =
    download;


  $("opp").onchange =
    async () => {

      updateAgentSummary();

      await start();
    };


  $("hints").onchange =
    () => {

      if(game){

        renderMoves(
          game
        );
      }
    };


  $("dl").hidden =
    backend !== "static" ||
    !saved().length;


  /*
   * Initialize renderer before requesting first battle.
   */
  start3D();


  updateAgentSummary();


  await start();
}


initialize();
(** 
   🧠 Benjy Brain - Agent Tracer
   Debug and trace agent execution in real-time
*)

(** Trace event types *)
type event_type =
  | AgentStart
  | AgentEnd
  | ReasoningStep
  | ToolCall
  | ToolResult
  | MemoryRead
  | MemoryWrite
  | LLMRequest
  | LLMResponse
  | Error
  | Warning

(** A trace event *)
type trace_event = {
  id: string;
  event_type: event_type;
  agent: string;
  action: string;
  input: string option;
  output: string option;
  duration_ms: int option;
  timestamp: float;
  metadata: (string * string) list;
}

(** A trace session *)
type trace_session = {
  session_id: string;
  agent_name: string;
  events: trace_event list ref;
  start_time: float;
  mutable end_time: float option;
  mutable status: string;
}

(** Event type to string *)
let event_type_to_string = function
  | AgentStart -> "AGENT_START"
  | AgentEnd -> "AGENT_END"
  | ReasoningStep -> "REASONING"
  | ToolCall -> "TOOL_CALL"
  | ToolResult -> "TOOL_RESULT"
  | MemoryRead -> "MEM_READ"
  | MemoryWrite -> "MEM_WRITE"
  | LLMRequest -> "LLM_REQ"
  | LLMResponse -> "LLM_RESP"
  | Error -> "ERROR"
  | Warning -> "WARNING"

(** Generate event ID *)
let generate_event_id () =
  let time = Unix.gettimeofday () |> int_of_float |> string_of_int in
  let rand = Random.int 9999 |> string_of_int in
  Printf.sprintf "evt_%s_%s" time rand

(** Create a trace event *)
let create_event 
    ~event_type 
    ~agent 
    ~action 
    ?input 
    ?output 
    ?duration_ms 
    ?(metadata=[]) 
    () =
  {
    id = generate_event_id ();
    event_type;
    agent;
    action;
    input;
    output;
    duration_ms;
    timestamp = Unix.gettimeofday ();
    metadata;
  }

(** Create a new trace session *)
let create_session ~session_id ~agent_name () =
  {
    session_id;
    agent_name;
    events = ref [];
    start_time = Unix.gettimeofday ();
    end_time = None;
    status = "running";
  }

(** Add event to session *)
let add_event session event =
  session.events := event :: !(session.events)

(** End session *)
let end_session session =
  session.end_time <- Some (Unix.gettimeofday ());
  session.status <- "completed"

(** Calculate session duration *)
let session_duration session =
  let end_t = match session.end_time with
    | Some t -> t
    | None -> Unix.gettimeofday ()
  in
  end_t -. session.start_time

(** Count events by type *)
let count_events_by_type session event_type =
  List.length (List.filter (fun e -> e.event_type = event_type) !(session.events))

(** Event to JSON *)
let event_to_json event =
  let open Yojson.Basic in
  `Assoc [
    ("id", `String event.id);
    ("type", `String (event_type_to_string event.event_type));
    ("agent", `String event.agent);
    ("action", `String event.action);
    ("input", match event.input with Some i -> `String i | None -> `Null);
    ("output", match event.output with Some o -> `String o | None -> `Null);
    ("duration_ms", match event.duration_ms with Some d -> `Int d | None -> `Null);
    ("timestamp", `Float event.timestamp);
  ]

(** Session to JSON *)
let session_to_json session =
  let events = List.map event_to_json (List.rev !(session.events)) in
  `Assoc [
    ("session_id", `String session.session_id);
    ("agent_name", `String session.agent_name);
    ("status", `String session.status);
    ("duration_seconds", `Float (session_duration session));
    ("event_count", `Int (List.length !(session.events)));
    ("events", `List events);
  ]

(** Print trace timeline *)
let print_timeline session =
  Printf.printf "\n🔍 TRACE TIMELINE: %s\n" session.agent_name;
  Printf.printf "═══════════════════════════════════════════════════════════════\n";
  
  let events = List.rev !(session.events) in
  List.iter (fun event ->
    let offset = event.timestamp -. session.start_time in
    let duration_str = match event.duration_ms with
      | Some ms -> Printf.sprintf " (%dms)" ms
      | None -> ""
    in
    let icon = match event.event_type with
      | AgentStart -> "🚀"
      | AgentEnd -> "🏁"
      | ReasoningStep -> "💭"
      | ToolCall -> "🔧"
      | ToolResult -> "📦"
      | MemoryRead -> "📖"
      | MemoryWrite -> "📝"
      | LLMRequest -> "🤖"
      | LLMResponse -> "💬"
      | Error -> "❌"
      | Warning -> "⚠️"
    in
    Printf.printf "[%7.3fs] %s %-12s %s%s\n"
      offset
      icon
      (event_type_to_string event.event_type)
      event.action
      duration_str
  ) events;
  
  Printf.printf "═══════════════════════════════════════════════════════════════\n";
  Printf.printf "Total duration: %.3fs | Events: %d\n\n"
    (session_duration session)
    (List.length events)

(** Analyze performance *)
let analyze_performance session =
  Printf.printf "\n⚡ PERFORMANCE ANALYSIS\n";
  Printf.printf "─────────────────────────────────────────────────────────────\n";
  
  (* Count by type *)
  let llm_count = count_events_by_type session LLMRequest in
  let tool_count = count_events_by_type session ToolCall in
  let reasoning_count = count_events_by_type session ReasoningStep in
  let error_count = count_events_by_type session Error in
  
  Printf.printf "🤖 LLM Calls: %d\n" llm_count;
  Printf.printf "🔧 Tool Calls: %d\n" tool_count;
  Printf.printf "💭 Reasoning Steps: %d\n" reasoning_count;
  
  if error_count > 0 then
    Printf.printf "❌ Errors: %d\n" error_count;
  
  (* Calculate average LLM time *)
  let llm_events = List.filter (fun e -> e.event_type = LLMResponse) !(session.events) in
  let llm_times = List.filter_map (fun e -> e.duration_ms) llm_events in
  if List.length llm_times > 0 then begin
    let avg = (List.fold_left (+) 0 llm_times) / (List.length llm_times) in
    Printf.printf "⏱️ Average LLM Response: %dms\n" avg;
    if avg > 2000 then
      Printf.printf "⚠️ Warning: LLM responses are slow (>2s)\n"
  end

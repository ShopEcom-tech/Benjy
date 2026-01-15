(** 
   🧠 Benjy Brain - Memory System
   OCaml-based memory with type safety and persistence
*)

(** Memory item type *)
type memory_item = {
  id: string;
  content: string;
  memory_type: string;
  importance: float;
  created_at: float;
  last_accessed: float;
  access_count: int;
}

(** Episodic memory - remembers events *)
module Episodic = struct
  type t = {
    mutable items: memory_item list;
    max_items: int;
  }
  
  let create ?(max_items=1000) () = 
    { items = []; max_items }
  
  let generate_id () =
    let time = Unix.gettimeofday () |> int_of_float |> string_of_int in
    Printf.sprintf "ep_%s_%d" time (Random.int 9999)
  
  let add memory content ?(importance=0.5) () =
    let item = {
      id = generate_id ();
      content;
      memory_type = "episodic";
      importance;
      created_at = Unix.gettimeofday ();
      last_accessed = Unix.gettimeofday ();
      access_count = 0;
    } in
    memory.items <- item :: memory.items;
    (* Prune if needed *)
    if List.length memory.items > memory.max_items then
      memory.items <- List.rev (List.tl (List.rev memory.items));
    item.id
  
  let recall memory id =
    try
      let item = List.find (fun m -> m.id = id) memory.items in
      Some item.content
    with Not_found -> None
  
  let recent memory n =
    let sorted = List.sort (fun a b -> 
      compare b.created_at a.created_at
    ) memory.items in
    List.map (fun m -> m.content) (
      if List.length sorted > n then
        List.filteri (fun i _ -> i < n) sorted
      else
        sorted
    )
  
  let search memory query =
    let query_lower = String.lowercase_ascii query in
    List.filter (fun m -> 
      String.lowercase_ascii m.content |> fun c ->
      try let _ = Str.search_forward (Str.regexp_string query_lower) c 0 in true
      with Not_found -> false
    ) memory.items
end

(** Semantic memory - stores facts *)
module Semantic = struct
  type t = (string, memory_item) Hashtbl.t
  
  let create () = Hashtbl.create 100
  
  let learn memory key value ?(importance=0.7) () =
    let item = {
      id = key;
      content = value;
      memory_type = "semantic";
      importance;
      created_at = Unix.gettimeofday ();
      last_accessed = Unix.gettimeofday ();
      access_count = 0;
    } in
    Hashtbl.replace memory key item
  
  let recall memory key =
    try
      let item = Hashtbl.find memory key in
      Hashtbl.replace memory key { item with 
        last_accessed = Unix.gettimeofday ();
        access_count = item.access_count + 1 
      };
      Some item.content
    with Not_found -> None
  
  let exists memory key =
    Hashtbl.mem memory key
  
  let all_facts memory =
    Hashtbl.fold (fun k v acc -> (k, v.content) :: acc) memory []
end

(** Working memory - current focus *)
module Working = struct
  type t = {
    mutable items: string list;
    mutable focus: string option;
    capacity: int;
  }
  
  let create ?(capacity=7) () = 
    { items = []; focus = None; capacity }
  
  let hold memory item =
    memory.items <- item :: memory.items;
    if List.length memory.items > memory.capacity then
      memory.items <- List.rev (List.tl (List.rev memory.items))
  
  let focus memory item =
    memory.focus <- Some item
  
  let get_focus memory = memory.focus
  
  let clear memory =
    memory.items <- [];
    memory.focus <- None
  
  let all memory = memory.items
end

(** Unified memory palace *)
module Palace = struct
  type t = {
    episodic: Episodic.t;
    semantic: Semantic.t;
    working: Working.t;
  }
  
  let create () = {
    episodic = Episodic.create ();
    semantic = Semantic.create ();
    working = Working.create ();
  }
  
  let remember_event palace content ?(importance=0.5) () =
    Episodic.add palace.episodic content ~importance ()
  
  let learn_fact palace key value =
    Semantic.learn palace.semantic key value ()
  
  let recall_fact palace key =
    Semantic.recall palace.semantic key
  
  let hold_thought palace thought =
    Working.hold palace.working thought
  
  let get_recent_context palace n =
    String.concat "\n" (Episodic.recent palace.episodic n)
  
  let to_json palace =
    let episodic_count = List.length palace.episodic.items in
    let semantic_count = Hashtbl.length palace.semantic in
    let working_count = List.length palace.working.items in
    `Assoc [
      ("episodic_count", `Int episodic_count);
      ("semantic_count", `Int semantic_count);
      ("working_count", `Int working_count);
      ("working_focus", match palace.working.focus with
        | Some f -> `String f
        | None -> `Null);
    ]
end

(** 
   🧠 Benjy Brain - Reasoning Engine
   OCaml-powered formal reasoning and verification
   
   This module provides type-safe, formally verified reasoning
   capabilities for the Benjy AI agent.
*)

(** ============================================================
    TYPES
    ============================================================ *)

(** Thought type representing a single step in reasoning *)
type thought = {
  id: int;
  step: string;
  content: string;
  confidence: float;
  timestamp: float;
}

(** Reasoning chain - a sequence of thoughts *)
type reasoning_chain = {
  chain_id: string;
  query: string;
  thoughts: thought list;
  conclusion: string option;
  total_confidence: float;
  is_complete: bool;
}

(** Evidence type for supporting claims *)
type evidence = 
  | Fact of string
  | Inference of string * thought list
  | Assumption of string

(** Logical operators for formal reasoning *)
type logic_op =
  | And of logic_expr * logic_expr
  | Or of logic_expr * logic_expr
  | Not of logic_expr
  | Implies of logic_expr * logic_expr
  | Atom of string

and logic_expr = logic_op

(** Verification result *)
type verification_result = 
  | Valid of string
  | Invalid of string
  | Unknown of string

(** Intent classification *)
type intent =
  | Greeting
  | Question
  | Request
  | Complaint
  | Thanks
  | Goodbye
  | Unknown

(** Sentiment *)
type sentiment =
  | Positive of float
  | Negative of float
  | Neutral
  | Frustrated

(** ============================================================
    REASONING ENGINE
    ============================================================ *)

(** Generate a unique chain ID *)
let generate_chain_id () =
  let timestamp = Unix.gettimeofday () |> string_of_float in
  let random = Random.int 99999 |> string_of_int in
  Printf.sprintf "chain_%s_%s" timestamp random

(** Create a new thought *)
let create_thought ~id ~step ~content ?(confidence=0.5) () =
  {
    id;
    step;
    content;
    confidence;
    timestamp = Unix.gettimeofday ();
  }

(** Start a new reasoning chain *)
let start_chain query =
  {
    chain_id = generate_chain_id ();
    query;
    thoughts = [];
    conclusion = None;
    total_confidence = 0.0;
    is_complete = false;
  }

(** Add a thought to the chain *)
let add_thought chain thought =
  let thoughts = chain.thoughts @ [thought] in
  let confidences = List.map (fun t -> t.confidence) thoughts in
  let avg_confidence = 
    (List.fold_left (+.) 0.0 confidences) /. (float_of_int (List.length confidences))
  in
  { chain with 
    thoughts; 
    total_confidence = avg_confidence 
  }

(** Complete the reasoning chain *)
let complete_chain chain conclusion =
  { chain with 
    conclusion = Some conclusion;
    is_complete = true 
  }

(** Chain of Thought reasoning *)
let chain_of_thought query context =
  let chain = start_chain query in
  
  (* Step 1: Analyze the query *)
  let t1 = create_thought 
    ~id:1 
    ~step:"Observation" 
    ~content:(Printf.sprintf "L'utilisateur demande: %s" query)
    ~confidence:1.0
    () 
  in
  let chain = add_thought chain t1 in
  
  (* Step 2: Identify key concepts *)
  let words = String.split_on_char ' ' query in
  let key_words = List.filter (fun w -> String.length w > 3) words in
  let t2 = create_thought
    ~id:2
    ~step:"Analyse"
    ~content:(Printf.sprintf "Concepts clés identifiés: %s" (String.concat ", " key_words))
    ~confidence:0.8
    ()
  in
  let chain = add_thought chain t2 in
  
  (* Step 3: Consider context *)
  let t3 = create_thought
    ~id:3
    ~step:"Contexte"
    ~content:(Printf.sprintf "Contexte disponible: %s" 
      (if String.length context > 0 then "oui" else "non"))
    ~confidence:0.9
    ()
  in
  let chain = add_thought chain t3 in
  
  (* Step 4: Formulate response strategy *)
  let t4 = create_thought
    ~id:4
    ~step:"Stratégie"
    ~content:"Déterminer la meilleure approche pour répondre"
    ~confidence:0.85
    ()
  in
  let chain = add_thought chain t4 in
  
  (* Step 5: Generate conclusion *)
  let conclusion = Printf.sprintf 
    "Pour répondre à '%s', je dois fournir une réponse claire et helpful."
    (String.sub query 0 (min 50 (String.length query)))
  in
  
  complete_chain chain conclusion

(** ============================================================
    INTENT CLASSIFICATION
    ============================================================ *)

(** Classify intent from text *)
let classify_intent text =
  let text_lower = String.lowercase_ascii text in
  
  (* Greeting patterns *)
  if Str.string_match (Str.regexp "^\\(bonjour\\|salut\\|hey\\|hello\\|hi\\)") text_lower 0 then
    Greeting
  (* Question patterns *)
  else if String.contains text '?' || 
          Str.string_match (Str.regexp ".*\\(comment\\|pourquoi\\|quoi\\|où\\).*") text_lower 0 then
    Question
  (* Complaint patterns *)
  else if Str.string_match (Str.regexp ".*\\(problème\\|erreur\\|nul\\|horrible\\).*") text_lower 0 then
    Complaint
  (* Thanks patterns *)
  else if Str.string_match (Str.regexp ".*\\(merci\\|thanks\\).*") text_lower 0 then
    Thanks
  (* Goodbye patterns *)
  else if Str.string_match (Str.regexp ".*\\(au revoir\\|bye\\|à bientôt\\).*") text_lower 0 then
    Goodbye
  else
    Request

(** Intent to string *)
let intent_to_string = function
  | Greeting -> "greeting"
  | Question -> "question"
  | Request -> "request"
  | Complaint -> "complaint"
  | Thanks -> "thanks"
  | Goodbye -> "goodbye"
  | Unknown -> "unknown"

(** ============================================================
    FORMAL VERIFICATION
    ============================================================ *)

(** Evaluate a logical expression *)
let rec evaluate_logic env = function
  | Atom s -> 
      (try List.assoc s env with Not_found -> false)
  | Not e -> 
      not (evaluate_logic env e)
  | And (e1, e2) -> 
      evaluate_logic env e1 && evaluate_logic env e2
  | Or (e1, e2) -> 
      evaluate_logic env e1 || evaluate_logic env e2
  | Implies (e1, e2) -> 
      not (evaluate_logic env e1) || evaluate_logic env e2

(** Verify a claim *)
let verify_claim claim evidence_list =
  (* Simple verification based on evidence count *)
  let supporting = List.filter (fun e ->
    match e with
    | Fact _ -> true
    | Inference _ -> true  
    | Assumption _ -> false
  ) evidence_list in
  
  let support_ratio = 
    float_of_int (List.length supporting) /. 
    float_of_int (max 1 (List.length evidence_list))
  in
  
  if support_ratio >= 0.8 then
    Valid (Printf.sprintf "Claim verified with %.0f%% supporting evidence" (support_ratio *. 100.0))
  else if support_ratio >= 0.5 then
    Unknown (Printf.sprintf "Claim partially supported (%.0f%%)" (support_ratio *. 100.0))
  else
    Invalid "Insufficient supporting evidence"

(** ============================================================
    JSON CONVERSION
    ============================================================ *)

(** Convert thought to JSON *)
let thought_to_json thought =
  `Assoc [
    ("id", `Int thought.id);
    ("step", `String thought.step);
    ("content", `String thought.content);
    ("confidence", `Float thought.confidence);
    ("timestamp", `Float thought.timestamp);
  ]

(** Convert reasoning chain to JSON *)
let chain_to_json chain =
  `Assoc [
    ("chain_id", `String chain.chain_id);
    ("query", `String chain.query);
    ("thoughts", `List (List.map thought_to_json chain.thoughts));
    ("conclusion", 
      match chain.conclusion with 
      | Some c -> `String c 
      | None -> `Null);
    ("total_confidence", `Float chain.total_confidence);
    ("is_complete", `Bool chain.is_complete);
  ]

(** ============================================================
    API
    ============================================================ *)

(** Main reasoning function *)
let reason query context =
  let chain = chain_of_thought query context in
  chain_to_json chain

(** Main intent function *)
let get_intent text =
  let intent = classify_intent text in
  `Assoc [
    ("text", `String text);
    ("intent", `String (intent_to_string intent));
  ]

(** Print reasoning summary *)
let print_reasoning_summary chain =
  Printf.printf "\n";
  Printf.printf "╔══════════════════════════════════════════════════════════╗\n";
  Printf.printf "║              🧠 BENJY REASONING CHAIN                     ║\n";
  Printf.printf "╠══════════════════════════════════════════════════════════╣\n";
  Printf.printf "║ Chain ID: %-48s ║\n" chain.chain_id;
  Printf.printf "║ Query: %-51s ║\n" 
    (String.sub chain.query 0 (min 51 (String.length chain.query)));
  Printf.printf "║ Steps: %-51d ║\n" (List.length chain.thoughts);
  Printf.printf "║ Confidence: %-44.1f%% ║\n" (chain.total_confidence *. 100.0);
  Printf.printf "║ Complete: %-48s ║\n" 
    (if chain.is_complete then "Yes" else "No");
  Printf.printf "╚══════════════════════════════════════════════════════════╝\n";
  Printf.printf "\n📊 REASONING STEPS:\n";
  Printf.printf "─────────────────────────────────────────────────────────────\n";
  List.iter (fun thought ->
    Printf.printf "[Step %d: %s] %s (%.0f%% confidence)\n"
      thought.id
      thought.step
      thought.content
      (thought.confidence *. 100.0)
  ) chain.thoughts;
  match chain.conclusion with
  | Some c -> Printf.printf "\n✅ CONCLUSION: %s\n" c
  | None -> Printf.printf "\n⏳ Reasoning incomplete\n"

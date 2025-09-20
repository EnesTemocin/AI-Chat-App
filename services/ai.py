from transformers import pipeline, AutoTokenizer, AutoModel
import torch
import re
from dateutil.parser import parse as parse_date
from datetime import datetime, timedelta

# --- QA model ---
qa_pipeline = pipeline(
    "question-answering",
    model="models/roberta-base-squad2"
)

# --- Embedding model ---
embed_model = AutoModel.from_pretrained("models/all-minilm-l6-v2")
embed_tokenizer = AutoTokenizer.from_pretrained("models/all-minilm-l6-v2")

def get_embedding(text: str):
    inputs = embed_tokenizer(text, return_tensors="pt", truncation=True, padding=True)
    with torch.no_grad():
        outputs = embed_model(**inputs)
        return outputs.last_hidden_state.mean(dim=1).squeeze()

def parse_line(line: str):
    match = re.match(r"^(.+?) said: (.*)$", line)
    if match:
        sender = match.group(1).strip()
        text = match.group(2).strip()
        return sender, text
    return None, line.strip()

def is_trivial(text: str) -> bool:
    trivial_words = {"hi", "hello", "hey", "test", "selam", "merhaba", "ok", "thank you", "thanks"}
    t = text.lower().strip()
    if t in trivial_words:
        return True
    if t.startswith("user:") or t.startswith("assistant:"):
        return True
    if re.match(r"\d{1,2}(:\d{2})?\s*(am|pm)?", text.lower()):
        return False
    if len(t.split()) <= 2:
        return True
    return False

def get_keywords(question):
    return set(re.findall(r'\w{4,}', question.lower()))

def extract_target_user(question: str, all_users: list, all_groups: list):
    q_lower = question.lower()
    for u in all_users:
        if u.lower() in q_lower:
            return u, False
    for g in all_groups:
        if g.lower() in q_lower:
            return g, True
    return None, False

def normalize_date_reference(text: str):
    """Convert relative date words to actual dates for comparison."""
    now = datetime.now()
    text = text.lower()
    if "today" in text:
        return now.date()
    if "tomorrow" in text:
        return (now + timedelta(days=1)).date()
    if "yesterday" in text:
        return (now - timedelta(days=1)).date()
    try:
        dt = parse_date(text, fuzzy=True)
        return dt.date()
    except Exception:
        return None

def select_relevant_context(question: str, history: str, target_user: str = None, top_k: int = 20):
    if not history.strip():
        return []

    lines = history.strip().split("\n")[-200:]
    q_emb = get_embedding(question)
    question_keywords = get_keywords(question)

    scored = []
    for line in lines:
        sender, text = parse_line(line)
        if is_trivial(text):
            continue

        # if a specific user is targeted, only consider their lines
        if target_user and sender and sender.lower() != target_user.lower():
            continue

        emb = get_embedding(line)
        sim = torch.nn.functional.cosine_similarity(q_emb, emb, dim=0).item()
        line_words = set(re.findall(r'\w+', line.lower()))
        sim += 1.5 * len(line_words.intersection(question_keywords))

        scored.append((sim, f"{sender} said: {text}"))

    scored.sort(reverse=True, key=lambda x: x[0])
    seen = set()
    filtered_lines = []
    for _, line in scored:
        if line not in seen:
            seen.add(line)
            filtered_lines.append(line)
    return filtered_lines[:top_k]

def answer_question(question, context, users_list=[], groups_list=[], current_user=None):
    target_user, is_group = extract_target_user(question, users_list, groups_list)
    clean_question = question

    filtered_lines = select_relevant_context(clean_question, context, target_user)
    print("🔎 Filtered context:\n", "\n".join(filtered_lines))

    if not filtered_lines:
        return {"answer": "I couldn't find anything about that."}

    candidate_answers = []
    for line in filtered_lines:
        sender, text = parse_line(line)
        if not sender or is_trivial(text):
            continue
        try:
            qa_result = qa_pipeline(question=clean_question, context=text)
            answer = qa_result.get("answer", "").strip()
            score = qa_result.get("score", 0)
            if not answer:
                continue

            # prefer time/date
            if re.search(r"\d{1,2}(:\d{2})?\s*(am|pm|o'clock)?", answer):
                score += 1.0

            candidate_answers.append({
                "sender": sender,
                "answer": answer,
                "score": score,
                "timestamp": extract_timestamp(line)
            })

        except Exception as e:
            print("⚠️ QA error on line:", line, e)

    if not candidate_answers:
        return {"answer": "I couldn't find anything about that."}

    # --- Case 1: target user specified ---
    if target_user:
        person_answers = [c for c in candidate_answers if c["sender"].lower() == target_user.lower()]
        if not person_answers:
            return {"answer": f"I couldn’t find anything from {target_user}."}
        best = max(person_answers, key=lambda x: (x["score"], x["timestamp"]))
        return {"answer": best["answer"], "person": best["sender"]}

    # --- Case 2: multiple people, but skip current user ---
    by_sender = {}
    for c in candidate_answers:
        # Don’t include the logged-in user as a candidate
        if current_user and c["sender"].lower() == current_user.lower():
            continue
        if c["sender"] not in by_sender:
            by_sender[c["sender"]] = []
        by_sender[c["sender"]].append(c)

    if len(by_sender) > 1:
        return {
            "needs_clarification": True,
            "candidates": list(by_sender.keys()),
            "message": f"I found multiple people with possible answers: {', '.join(by_sender.keys())}. Who do you mean?"
        }

    if not by_sender:
        return {"answer": "I couldn't find anything relevant (your own messages were ignored)."}

    # --- Case 3: only one person found ---
    only_person = list(by_sender.keys())[0]
    best = max(by_sender[only_person], key=lambda x: (x["timestamp"], x["score"]))
    return {"answer": best["answer"], "person": only_person}


def extract_timestamp(line: str):
    matches = re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", line)
    if matches:
        try:
            return datetime.fromisoformat(matches[0])
        except:
            pass
    return datetime.now()

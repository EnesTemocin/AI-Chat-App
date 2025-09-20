from flask import Blueprint, request, jsonify, session
from services.ai import answer_question
from services.chat_history import get_all_groups, get_all_users, load_all_messages
from services.ai_memory import get_user_history, save_user_message
import re

ai_bp = Blueprint("ai", __name__, url_prefix="/ai")

def extract_target_user(question, users_list):
    """Return the username mentioned in the question if any."""
    question_lower = question.lower()
    for user in users_list:
        if user.lower() in question_lower:
            return user
    return None

@ai_bp.route("/ask", methods=["POST"])
def ask():
    data = request.get_json()
    question = data.get("question", "").strip()

    username = session.get("username", None)
    if not username:
        return jsonify({"error": "Not logged in"}), 401

    if not question:
        return jsonify({"answer": "Please ask me something."})

    # Load stored AI history
    history = get_user_history(username)

    # Load raw user chat history
    raw_context = load_all_messages(username, perspective_only=False, for_ai=True)

    users_list = get_all_users()
    groups_list = get_all_groups()

    # Detect if the question mentions a specific user
    target_user = extract_target_user(question, users_list)

    if target_user:
        context_lines = [
            line for line in raw_context.split("\n")
            if line.lower().startswith(f"{target_user.lower()} said:")
            or line.lower().startswith(f"{username.lower()} said:")
        ]
        context = "\n".join(context_lines)
    else:
        context = raw_context

    # Build conversation context (last N Q&A + factual history)
    memory_snippets = [f"{msg['role']}: {msg['content']}" for msg in history[-6:]]
    full_context = "\n".join(memory_snippets) + "\n\n" + context

    try:
        result = answer_question(
            question,
            full_context,
            users_list=users_list,
            groups_list=groups_list,
            current_user=username
        )

        # Handle clarification separately
        if result.get("needs_clarification"):
            response = {
                "needs_clarification": True,
                "candidates": result.get("candidates", []),
                "message": result.get("message", "I found multiple possible answers.")
            }
            # Save user question only (AI didn’t give a final answer yet)
            save_user_message(username, "user", question)
            print(f"🤔 Clarification needed: {response}")
            return jsonify(response)

        # Normal single answer case
        answer = result.get("answer", "I couldn't find anything about that.")
        save_user_message(username, "user", question)
        save_user_message(username, "assistant", answer)
        print(f"🧪 Answer returned: {answer}")
        return jsonify({"answer": answer})

    except Exception as e:
        return jsonify({"answer": f"Error: {str(e)}"})


@ai_bp.route("/history", methods=["GET"])
def history():
    username = session.get("username", None)
    if not username:
        return jsonify([])
    return jsonify(get_user_history(username))

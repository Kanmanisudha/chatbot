from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import json
import re
from datetime import datetime
from difflib import SequenceMatcher

app = Flask(__name__)
CORS(app)

# Load knowledge base
with open("knowledge_base.json", "r", encoding="utf-8") as f:
    knowledge_base = json.load(f)

def preprocess_query(query):
    """Clean and normalize user query"""
    query = query.lower().strip()
    # Remove special characters but keep spaces
    query = re.sub(r'[^\w\s]', '', query)
    return query

def calculate_similarity(str1, str2):
    """Calculate similarity ratio between two strings"""
    return SequenceMatcher(None, str1, str2).ratio()

def find_best_match(user_query, threshold=0.6):
    """Find the best matching response from knowledge base"""
    user_query = preprocess_query(user_query)
    
    best_match = None
    highest_score = 0
    
    # Check each category
    for category, items in knowledge_base.items():
        if category == "metadata":
            continue
            
        for item in items:
            # Check against all keywords
            for keyword in item.get("keywords", []):
                score = calculate_similarity(user_query, keyword.lower())
                
                # Also check if keyword is contained in query
                if keyword.lower() in user_query:
                    score = max(score, 0.8)
                    
                if score > highest_score:
                    highest_score = score
                    best_match = item
    
    # Return best match if above threshold
    if highest_score >= threshold:
        return best_match
    
    return None

def get_greeting_response():
    """Return a greeting message"""
    return {
        "answer": knowledge_base["metadata"]["welcome_message"],
        "category": "greeting",
        "suggestions": knowledge_base["metadata"]["quick_topics"]
    }

def get_fallback_response():
    """Return fallback message when no match found"""
    return {
        "answer": knowledge_base["metadata"]["fallback_message"],
        "category": "fallback",
        "suggestions": knowledge_base["metadata"]["quick_topics"]
    }

@app.route('/')
def index():
    """Serve the chatbot interface"""
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat messages"""
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({"error": "Empty message"}), 400
        
        # Check for greetings
        greetings = ['hi', 'hello', 'hey', 'greetings', 'good morning', 'good afternoon', 'good evening']
        if any(greeting in user_message.lower() for greeting in greetings):
            return jsonify(get_greeting_response())
        
        # Find best match in knowledge base
        match = find_best_match(user_message)
        
        if match:
            response = {
                "answer": match["answer"],
                "category": match.get("category", "general"),
                "related_links": match.get("related_links", [])
            }
            return jsonify(response)
        else:
            return jsonify(get_fallback_response())
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/topic/<topic>', methods=['GET'])
def get_topic_info(topic):
    """Get information about a specific topic"""
    try:
        topic_lower = topic.lower()
        
        # Find items related to this topic
        results = []
        for category, items in knowledge_base.items():
            if category == "metadata":
                continue
            
            if category.lower() == topic_lower or topic_lower in category.lower():
                results.extend(items)
        
        if results:
            # Return the first item or a summary
            return jsonify({
                "answer": results[0]["answer"],
                "category": topic,
                "items": len(results)
            })
        else:
            return jsonify(get_fallback_response())
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/metadata', methods=['GET'])
def get_metadata():
    """Get chatbot metadata"""
    return jsonify(knowledge_base.get("metadata", {}))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
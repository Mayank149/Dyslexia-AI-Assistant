from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from transformers import T5Tokenizer, T5ForConditionalGeneration
import torch
import logging
import os

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend integration

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load model with error handling
model_path = "t5_simplifier_model/t5_simplifier_model"
try:
    logger.info("Loading T5 model and tokenizer...")
    tokenizer = T5Tokenizer.from_pretrained(model_path)
    model = T5ForConditionalGeneration.from_pretrained(model_path)
    logger.info("Model loaded successfully!")
except Exception as e:
    logger.error(f"Failed to load model: {e}")
    raise

@app.route('/simplify', methods=['POST'])
def simplify():
    try:
        # Validate request
        if not request.is_json:
            return jsonify({"error": "Request must be JSON"}), 400
        
        data = request.get_json()
        if not data:
            return jsonify({"error": "No JSON data provided"}), 400
        
        text = data.get("text", "").strip()
        if not text:
            return jsonify({"error": "No text provided"}), 400
        
        if len(text) > 2000:  # Reasonable limit
            return jsonify({"error": "Text too long. Please limit to 2000 characters."}), 400
        
        logger.info(f"Simplifying text of length: {len(text)}")
        
        # Prepare input for T5 model
        input_text = "simplify: " + text
        inputs = tokenizer.encode(
            input_text, 
            return_tensors="pt", 
            max_length=512, 
            truncation=True,
            padding=True
        )

        # Generate simplified text
        with torch.no_grad():
            outputs = model.generate(
                inputs, 
                max_length=512, 
                num_beams=4, 
                early_stopping=True,
                do_sample=False,
                temperature=0.7
            )
        
        simplified_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Clean up the output (remove the "simplify:" prefix if present)
        if simplified_text.lower().startswith("simplify:"):
            simplified_text = simplified_text[9:].strip()
        
        logger.info("Text simplified successfully")
        return jsonify({
            "simplified_text": simplified_text,
            "original_length": len(text),
            "simplified_length": len(simplified_text)
        })
        
    except Exception as e:
        logger.error(f"Error in simplify endpoint: {e}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "model_loaded": True,
        "service": "T5 Text Simplifier"
    })

@app.route('/', methods=['GET'])
def index():
    """Serve the main application page"""
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
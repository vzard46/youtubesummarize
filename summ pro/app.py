from flask import Flask, render_template, request, jsonify, send_file
import project
import os

app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/summarize', methods=['POST'])
def summarize():
    data = request.json
    url = data.get('url')
    
    if not url:
        return jsonify({"error": "No URL provided"}), 400

    try:
        # Calls the existing logic
        summary_text = project.summarize_video(url)
        
        # Check if error message was returned (simple string check based on project.py)
        if summary_text.startswith("Error occurred:"):
             return jsonify({"error": summary_text}), 500

        # The project.py creates 'summary.pdf' in the current directory
        # We'll rename it or serve it directly.
        # Ideally, we'd make project.py return the filename or save to a temp path.
        # For now, we assume 'summary.pdf' is created in CWD.
        if os.path.exists("summary.pdf"):
            # Move to static for easy access or serve via specific route
            # Let's serve via specific route to avoid caching issues with same name
            pass

        return jsonify({
            "summary": summary_text,
            "pdf_url": "/download_pdf"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/download_pdf')
def download_pdf():
    try:
        return send_file("summary.pdf", as_attachment=True)
    except Exception as e:
        return str(e), 404

if __name__ == '__main__':
    # host='0.0.0.0' makes the server accessible from other devices on the network
    app.run(debug=True, host='0.0.0.0', port=8000)

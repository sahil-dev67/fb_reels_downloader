from flask import Flask, render_template_string, request, jsonify
import yt_dlp

app = Flask(__name__)

# ==========================================
#  THE FRONTEND (HTML/CSS/JS)
# ==========================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FB Saver Pro - Real Downloader</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap" rel="stylesheet">
    <style>
        :root { --fb: #0866FF; --bg: #f0f2f5; --text: #1c1e21; }
        body { font-family: 'Inter', sans-serif; background: var(--bg); display: flex; height: 100vh; justify-content: center; align-items: center; margin: 0; }
        
        .card {
            background: white; width: 90%; max-width: 450px; padding: 40px;
            border-radius: 16px; box-shadow: 0 8px 24px rgba(0,0,0,0.1);
            text-align: center;
        }
        
        h1 { color: var(--fb); margin-bottom: 5px; font-size: 28px; }
        p { color: #65676b; margin-bottom: 25px; font-size: 14px; }
        
        .input-box { position: relative; margin-bottom: 20px; }
        input {
            width: 100%; padding: 15px 15px 15px 45px; border: 2px solid #ddd;
            border-radius: 8px; font-size: 16px; box-sizing: border-box; outline: none; transition: 0.3s;
        }
        input:focus { border-color: var(--fb); box-shadow: 0 0 0 4px rgba(8, 102, 255, 0.1); }
        .input-icon { position: absolute; left: 15px; top: 50%; transform: translateY(-50%); color: #aaa; }
        
        button {
            width: 100%; padding: 15px; background: var(--fb); color: white;
            border: none; border-radius: 8px; font-size: 16px; font-weight: bold;
            cursor: pointer; transition: 0.2s;
        }
        button:hover { background: #0056b3; }
        button:disabled { background: #ccc; cursor: not-allowed; }

        .loader { display: none; margin-top: 15px; color: var(--fb); font-weight: 600; }
        .error { color: #d32f2f; background: #ffebee; padding: 10px; border-radius: 6px; margin-top: 15px; display: none; font-size: 14px;}
        
        /* Modal for Download */
        .modal {
            position: fixed; top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(0,0,0,0.5); display: none; justify-content: center; align-items: center;
        }
        .modal-content { background: white; padding: 30px; border-radius: 12px; width: 300px; text-align: center; }
        .success-btn { background: #42b72a; margin-top: 10px; text-decoration: none; display: inline-block; width: 100%; padding: 15px; box-sizing: border-box; border-radius: 8px; color: white; font-weight: bold; }
        .close-btn { background: #ddd; color: #333; margin-top: 10px; }
    </style>
</head>
<body>

<div class="card">
    <h1><i class="fab fa-facebook"></i> FB Saver</h1>
    <p>Paste a Video/Reel link to process</p>

    <div class="input-box">
        <i class="fas fa-link input-icon"></i>
        <input type="text" id="url" placeholder="https://www.facebook.com/watch/...">
    </div>

    <button onclick="getLink()" id="btn">Get Video</button>

    <div class="loader" id="loader"><i class="fas fa-spinner fa-spin"></i> Processing Video...</div>
    <div class="error" id="errorMsg"></div>
</div>

<div class="modal" id="modal">
    <div class="modal-content">
        <h2 style="color:#42b72a">Video Ready!</h2>
        <p id="vidTitle" style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Title</p>
        <a id="dlLink" href="#" target="_blank" class="success-btn">
            <i class="fas fa-download"></i> Download HD
        </a>
        <button class="close-btn" onclick="location.reload()">Convert Another</button>
    </div>
</div>

<script>
    async function getLink() {
        const url = document.getElementById('url').value;
        const btn = document.getElementById('btn');
        const loader = document.getElementById('loader');
        const errorMsg = document.getElementById('errorMsg');

        // Reset UI
        errorMsg.style.display = 'none';
        
        if (!url) {
            errorMsg.innerText = "Please paste a link first.";
            errorMsg.style.display = 'block';
            return;
        }

        // Start Loading
        btn.disabled = true;
        btn.innerText = "Please Wait...";
        loader.style.display = 'block';

        try {
            // Call Python Backend
            const response = await fetch('/get-video', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: url })
            });

            const data = await response.json();

            if (data.error) {
                throw new Error(data.error);
            }

            // Success! Show Modal
            document.getElementById('modal').style.display = 'flex';
            document.getElementById('dlLink').href = data.download_url;
            document.getElementById('vidTitle').innerText = data.title || "Facebook Video";
            
        } catch (err) {
            errorMsg.innerText = "Error: " + err.message;
            errorMsg.style.display = 'block';
            btn.disabled = false;
            btn.innerText = "Get Video";
            loader.style.display = 'none';
        }
    }
</script>

</body>
</html>
"""

# ==========================================
#  THE BACKEND (PYTHON LOGIC)
# ==========================================

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/get-video', methods=['POST'])
def get_video():
    data = request.json
    url = data.get('url')

    if not url:
        return jsonify({'error': 'No URL provided'}), 400

    try:
        # Configuration for yt-dlp to get the direct URL
        ydl_opts = {
            'format': 'best',  # Get best quality
            'quiet': True,
            'no_warnings': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extract info without downloading to disk
            info = ydl.extract_info(url, download=False)
            
            # Get the direct video link (usually valid for a few hours)
            video_url = info.get('url')
            title = info.get('title', 'Video')

            return jsonify({
                'status': 'success',
                'download_url': video_url,
                'title': title
            })

    except Exception as e:
        return jsonify({'error': f"Failed to fetch video. Is the link private? ({str(e)})"}), 500

if __name__ == '__main__':
    print("App is running! Open http://127.0.0.1:5000 in your browser.")
    app.run(debug=True)
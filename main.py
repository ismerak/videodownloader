import os
import re
import json
from flask import Flask, render_template_string, request, jsonify, send_file
import yt_dlp

app = Flask(__name__)

# បង្កើត Folder សម្រាប់ទុកវីដេអូបណ្តោះអាសន្ន
DOWNLOAD_FOLDER = 'downloads'
if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

# HTML Template ជាមួយ Tailwind CSS
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="km">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Video Downloader Pro - ទាញយកវីដេអូគ្រប់ប្រភេទ</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@300;400;700&display=swap');
        body { font-family: 'Kantumruy Pro', sans-serif; background: #0f172a; color: white; }
        .gradient-text { background: linear-gradient(90deg, #38bdf8, #818cf8); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    </style>
</head>
<body class="min-h-screen flex flex-col items-center justify-center p-4">

    <!-- Header Section -->
    <div class="text-center mb-10 animate-fade-in">
        <h1 class="text-4xl md:text-6xl font-bold mb-4 gradient-text">Video Downloader Pro</h1>
        <p class="text-slate-400 text-lg">ទាញយកវីដេអូពី YouTube, TikTok, FB, IG បានយ៉ាងរហ័ស និងកម្រិតច្បាស់បំផុត</p>
    </div>

    <!-- Main Card -->
    <div class="w-full max-w-3xl bg-slate-800/50 p-6 md:p-10 rounded-3xl border border-slate-700 backdrop-blur-xl shadow-2xl">
        <div class="relative mb-6">
            <input type="text" id="videoUrl" placeholder="ផាស (Paste) លីងវីដេអូនៅទីនេះ..." 
                class="w-full p-4 pr-32 rounded-xl bg-slate-900 border border-slate-700 focus:outline-none focus:ring-2 focus:ring-sky-500 text-white placeholder-slate-500">
            <button onclick="fetchInfo()" id="btnFetch"
                class="absolute right-2 top-2 bottom-2 bg-sky-500 hover:bg-sky-600 px-6 rounded-lg font-bold transition-all active:scale-95">
                ឆែកមើល
            </button>
        </div>

        <!-- Loading State -->
        <div id="loader" class="hidden text-center py-10">
            <div class="inline-block w-12 h-12 border-4 border-sky-500 border-t-transparent rounded-full animate-spin"></div>
            <p class="mt-4 text-slate-400">កំពុងវិភាគវីដេអូ...</p>
        </div>

        <!-- Result Section -->
        <div id="result" class="hidden space-y-6">
            <div class="flex flex-col md:flex-row gap-6 p-4 bg-slate-900/50 rounded-2xl">
                <img id="thumbnail" src="" alt="Thumbnail" class="w-full md:w-48 rounded-xl object-cover shadow-lg">
                <div class="flex-1">
                    <h2 id="videoTitle" class="text-xl font-bold mb-2 line-clamp-2">ចំណងជើងវីដេអូ</h2>
                    <p id="videoUploader" class="text-slate-400 text-sm mb-4">ឈ្មោះម្ចាស់វីដេអូ</p>
                    
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <!-- MP4 Download Button -->
                        <button onclick="downloadVideo('best')" 
                            class="flex items-center justify-center gap-2 bg-green-600 hover:bg-green-700 p-3 rounded-xl font-bold transition-colors">
                            <i class="fas fa-video"></i> ទាញយក MP4 (Full HD)
                        </button>
                        <!-- MP3 Download Button -->
                        <button onclick="downloadVideo('mp3')" 
                            class="flex items-center justify-center gap-2 bg-amber-500 hover:bg-amber-600 p-3 rounded-xl font-bold transition-colors">
                            <i class="fas fa-music"></i> ទាញយក MP3
                        </button>
                    </div>
                </div>
            </div>
            <div id="progress" class="hidden">
                <div class="w-full bg-slate-700 h-2 rounded-full overflow-hidden">
                    <div id="progressBar" class="bg-sky-500 h-full w-0 transition-all duration-300"></div>
                </div>
                <p class="text-center text-xs text-slate-400 mt-2">កំពុងទាញយក... សូមកុំបិទផ្ទាំងនេះ</p>
            </div>
        </div>
    </div>

    <!-- Footer -->
    <footer class="mt-10 text-slate-500 text-sm">
        &copy; 2024 Video Downloader Pro | បង្កើតដោយ Python & Flask
    </footer>

    <script>
        async function fetchInfo() {
            const url = document.getElementById('videoUrl').value;
            if (!url) return alert('សូមបញ្ជាក់លីងវីដេអូ!');

            const loader = document.getElementById('loader');
            const result = document.getElementById('result');
            const btn = document.getElementById('btnFetch');

            loader.classList.remove('hidden');
            result.classList.add('hidden');
            btn.disabled = true;

            try {
                const res = await fetch('/api/info', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({url})
                });
                const data = await res.json();

                if (data.error) throw new Error(data.error);

                document.getElementById('thumbnail').src = data.thumbnail;
                document.getElementById('videoTitle').innerText = data.title;
                document.getElementById('videoUploader').innerText = "ឆានែល/ម្ចាស់: " + (data.uploader || 'Unknown');
                
                loader.classList.add('hidden');
                result.classList.remove('hidden');
            } catch (err) {
                alert('កំហុស: ' + err.message);
                loader.classList.add('hidden');
            } finally {
                btn.disabled = false;
            }
        }

        async function downloadVideo(type) {
            const url = document.getElementById('videoUrl').value;
            const progress = document.getElementById('progress');
            const bar = document.getElementById('progressBar');
            
            progress.classList.remove('hidden');
            bar.style.width = '30%';

            try {
                // ផ្ញើសំណើទៅទាញយក
                window.location.href = `/api/download?url=${encodeURIComponent(url)}&type=${type}`;
                
                // បង្ហាញការរីកចម្រើនបន្លំ (Fake Progress) ព្រោះការ Download ជា Direct Link
                setTimeout(() => { bar.style.width = '100%'; }, 2000);
                setTimeout(() => { progress.classList.add('hidden'); bar.style.width = '0%'; }, 5000);
            } catch (err) {
                alert('ការទាញយកមានបញ្ហា!');
                progress.classList.add('hidden');
            }
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/info', methods=['POST'])
def get_info():
    data = request.json
    url = data.get('url')
    
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return jsonify({
                'title': info.get('title'),
                'thumbnail': info.get('thumbnail'),
                'uploader': info.get('uploader'),
                'duration': info.get('duration')
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/download')
def download():
    video_url = request.args.get('url')
    download_type = request.args.get('type', 'best')
    
    # កំណត់ជម្រើសទាញយក
    if download_type == 'mp3':
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': f'{DOWNLOAD_FOLDER}/%(title)s.%(ext)s',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }
    else:
        ydl_opts = {
            'format': 'bestvideo+bestaudio/best',
            'outtmpl': f'{DOWNLOAD_FOLDER}/%(title)s.%(ext)s',
            'merge_output_format': 'mp4',
        }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=True)
            filename = ydl.prepare_filename(info)
            
            # ប្តូរឈ្មោះ Extension បើជា MP3
            if download_type == 'mp3':
                filename = os.path.splitext(filename)[0] + '.mp3'
            
            return send_file(filename, as_attachment=True)
    except Exception as e:
        return str(e), 400

if __name__ == '__main__':
    app.run(debug=True, port=5000)
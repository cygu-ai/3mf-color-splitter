from flask import Flask, render_template, request, jsonify, send_file
import os
import json
import logging
from datetime import datetime
from pathlib import Path
from werkzeug.utils import secure_filename
from 3mf_splitter import ThreeMFColorSplitter

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/app/logs/3mf_splitter.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = '/app/input'
OUTPUT_FOLDER = '/app/output'
ALLOWED_EXTENSIONS = {'3mf'}
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs('/app/logs', exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'}), 200

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle file upload"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Only .3mf files allowed'}), 400
        
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        # Remove old file if exists
        if os.path.exists(filepath):
            os.remove(filepath)
        
        file.save(filepath)
        logger.info(f"File uploaded: {filename}")
        
        return jsonify({
            'success': True,
            'filename': filename,
            'filepath': filepath,
            'size': os.path.getsize(filepath)
        }), 200
    
    except Exception as e:
        logger.error(f"Upload error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/split', methods=['POST'])
def split_file():
    """Process the file and split by color"""
    try:
        data = request.get_json()
        filepath = data.get('filepath')
        
        if not filepath or not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 400
        
        logger.info(f"Starting split process for {filepath}")
        
        # Create output subdirectory for this job
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        job_output_dir = os.path.join(OUTPUT_FOLDER, f"split_{timestamp}")
        os.makedirs(job_output_dir, exist_ok=True)
        
        # Run splitter
        splitter = ThreeMFColorSplitter(filepath, job_output_dir)
        result = splitter.split_by_color()
        
        if result['success']:
            logger.info(f"Split completed: {result['total_colors']} colors found")
            
            # Prepare response with file details
            files_info = []
            for color, file_data in result['files'].items():
                files_info.append({
                    'color': color,
                    'filename': file_data['filename'],
                    'objects': len(file_data['objects']),
                    'download_url': f"/api/download/{timestamp}/{file_data['filename']}"
                })
            
            return jsonify({
                'success': True,
                'total_colors': result['total_colors'],
                'timestamp': timestamp,
                'files': files_info
            }), 200
        else:
            logger.error(f"Split failed: {result.get('error')}")
            return jsonify({'error': result.get('error')}), 500
    
    except Exception as e:
        logger.error(f"Split error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/download/<timestamp>/<filename>')
def download_file(timestamp, filename):
    """Download split file"""
    try:
        filepath = os.path.join(OUTPUT_FOLDER, f"split_{timestamp}", filename)
        
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        return send_file(
            filepath,
            mimetype='application/x-3mf',
            as_attachment=True,
            download_name=filename
        )
    
    except Exception as e:
        logger.error(f"Download error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/jobs', methods=['GET'])
def list_jobs():
    """List all completed jobs"""
    try:
        jobs = []
        if os.path.exists(OUTPUT_FOLDER):
            for job_dir in sorted(os.listdir(OUTPUT_FOLDER), reverse=True):
                if job_dir.startswith('split_'):
                    job_path = os.path.join(OUTPUT_FOLDER, job_dir)
                    files = os.listdir(job_path)
                    jobs.append({
                        'timestamp': job_dir.replace('split_', ''),
                        'file_count': len(files),
                        'files': files
                    })
        
        return jsonify({'jobs': jobs}), 200
    
    except Exception as e:
        logger.error(f"Jobs list error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/cleanup', methods=['POST'])
def cleanup_files():
    """Cleanup old output files"""
    try:
        import shutil
        
        data = request.get_json()
        timestamp = data.get('timestamp')
        
        if not timestamp:
            return jsonify({'error': 'Timestamp required'}), 400
        
        job_path = os.path.join(OUTPUT_FOLDER, f"split_{timestamp}")
        
        if os.path.exists(job_path):
            shutil.rmtree(job_path)
            logger.info(f"Cleaned up job: {timestamp}")
            return jsonify({'success': True}), 200
        
        return jsonify({'error': 'Job not found'}), 404
    
    except Exception as e:
        logger.error(f"Cleanup error: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    logger.info("Starting 3MF Color Splitter")
    app.run(host='0.0.0.0', port=5000, debug=False)

# routes/reports.py
from flask import Blueprint, render_template, session, redirect, request, jsonify, send_file
import base64
from datetime import datetime
import io
import os
from config import Config
from database import save_report_record, get_user_reports, get_report_by_id, delete_report_record
import sqlite3
import json

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/reports')
def reports_page():
    if 'user_id' not in session:
        return redirect('/login')
    return render_template('reports.html')

@reports_bp.route('/api/saved-reports', methods=['GET'])
def list_saved_reports():
    """Return PDF reports generated from the Detection page for the logged-in user."""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    res = get_user_reports(session['user_id'])
    if not res.get('success'):
        return jsonify(res), 500
    # Keep only records whose PDF file exists on disk
    valid_reports = []
    for rep in res['reports']:
        pdf_path = os.path.abspath(os.path.join(Config.REPORT_FOLDER, rep['pdf_filename']))
        if os.path.exists(pdf_path):
            valid_reports.append(rep)
    return jsonify({'success': True, 'reports': valid_reports})

@reports_bp.route('/api/download-saved-report/<int:report_id>', methods=['GET'])
def download_saved_report(report_id):
    """Download a previously generated Detection PDF report."""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    report = get_report_by_id(report_id, session['user_id'])
    if not report:
        return jsonify({'success': False, 'message': 'Report not found'}), 404
    pdf_path = os.path.abspath(os.path.join(Config.REPORT_FOLDER, report['pdf_filename']))
    if not os.path.exists(pdf_path):
        return jsonify({'success': False, 'message': 'Report PDF file not found'}), 404
    as_attachment = request.args.get('view') != '1'
    with open(pdf_path, 'rb') as f:
        pdf_bytes = io.BytesIO(f.read())
    return send_file(
        pdf_bytes,
        as_attachment=as_attachment,
        download_name=report['pdf_filename'],
        mimetype='application/pdf'
    )

@reports_bp.route('/api/delete-saved-report/<int:report_id>', methods=['DELETE'])
def delete_saved_report(report_id):
    """Delete a saved report record and its PDF file."""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    report = get_report_by_id(report_id, session['user_id'])
    if not report:
        return jsonify({'success': False, 'message': 'Report not found'}), 404
    pdf_path = os.path.abspath(os.path.join(Config.REPORT_FOLDER, report['pdf_filename']))
    delete_report_record(report_id, session['user_id'])
    if os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except OSError:
            pass
    return jsonify({'success': True, 'message': 'Report deleted'})

@reports_bp.route('/api/user-history', methods=['GET'])
def get_user_history():
    """Get user's analysis history"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    
    try:
        conn = sqlite3.connect(Config.DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, image_filename, prediction, confidence, analysis_time, created_at
            FROM analysis_history 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT 100
        ''', (session['user_id'],))
        
        history = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return jsonify({'success': True, 'history': history})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e), 'history': []})

@reports_bp.route('/api/download-report', methods=['POST'])
def download_report():
    try:
        data = request.json
        result = data['result']
        
        # Decode images from base64
        original_image = base64.b64decode(result['original_image'])
        overlay_image = base64.b64decode(result['overlay_image'])
        heatmap_image = base64.b64decode(result['heatmap_image'])
        comparison_image = base64.b64decode(result['comparison_image'])
        
        from utils.image_utils import decode_to_array
        from utils.pdf_generator import generate_pdf_report
        
        original_arr = decode_to_array(original_image)
        overlay_arr = decode_to_array(overlay_image)
        heatmap_arr = decode_to_array(heatmap_image)
        comparison_arr = decode_to_array(comparison_image)
        
        if 'user_name' in session and not result.get('user_name'):
            result['user_name'] = session['user_name']

        pdf_path = generate_pdf_report(
            result, original_arr, overlay_arr, heatmap_arr, comparison_arr,
            result['probability_chart'], result['detailed_metrics'],
            Config.UPLOAD_FOLDER, Config.REPORT_FOLDER
        )
        pdf_abs_path = os.path.abspath(pdf_path)
        pdf_filename = os.path.basename(pdf_abs_path)

        # Save downloaded Detection report so it appears in the Reports section
        if 'user_id' in session:
            save_report_record(
                user_id=session['user_id'],
                prediction=result.get('prediction', 'unknown'),
                confidence=float(result.get('confidence', 0.0)),
                pdf_filename=pdf_filename,
                analysis_id=result.get('analysis_id')
            )
        
        with open(pdf_abs_path, 'rb') as f:
            pdf_bytes = io.BytesIO(f.read())
        return send_file(
            pdf_bytes,
            as_attachment=True, 
            download_name=pdf_filename,
            mimetype='application/pdf'
        )
    
    except Exception as e:
        print(f"Error generating PDF: {str(e)}")
        return jsonify({'error': str(e)}), 500

@reports_bp.route('/api/analysis/<int:analysis_id>', methods=['GET'])
def get_analysis(analysis_id):
    """Get analysis details by ID"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    try:
        conn = sqlite3.connect(Config.DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM analysis_history 
            WHERE id = ? AND user_id = ?
        ''', (analysis_id, session['user_id']))
        
        analysis = cursor.fetchone()
        conn.close()
        
        if analysis:
            # Parse probabilities JSON
            analysis_dict = dict(analysis)
            if analysis_dict.get('probabilities'):
                analysis_dict['probabilities'] = json.loads(analysis_dict['probabilities'])
            return jsonify({'success': True, 'analysis': analysis_dict})
        return jsonify({'success': False, 'message': 'Analysis not found'}), 404
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
from flask import Flask, jsonify
import socket

app = Flask(__name__)
app.json.sort_keys = False  # keep the JSON fields in the order written below
app.json.compact = False    # indented JSON, easy to read in the browser

APP_VERSION = 'v2'


@app.route('/')
def home():
    return jsonify({
        'status': 'success',
        'message': 'Hello from inside a Docker Container!'
    })


@app.route('/info')
def info():
    """Lab 11 graded exercise (Task A): research metadata endpoint."""
    return jsonify({
        'status': 'success',
        'image_version': APP_VERSION,
        'container_id': socket.gethostname(),
        'student': {
            'name': 'Urwa Kashaf',
            'roll_number': '231984',
            'section': 'BSSE-7B',
            'university': 'Air University, Islamabad'
        },
        'research_project': {
            'title': 'SENTINEL-LSNM: Severity-Aware and Explainable Risk Triage '
                     'for Machine-Learning Intrusion Detection on the LSNM2024 Dataset',
            'base_paper': 'End-to-End Threat Hunting with a Novel Multiclass Dataset '
                          'for Intelligent Intrusion Detection (Abu Al-Haija et al., 2025)',
            'dataset': 'LSNM2024 (100,000 packets, 44 features)',
            'deployed_model': 'LightGBM (96.12% accuracy, 98.36% precision)',
            'novelty': 'CVSS v3.1 severity, MITRE ATT&CK mapping, 0-100 risk score, '
                       'P1-P5 priority and SHAP explanations',
            'repository': 'https://github.com/urwakashaf2002-beep/intrusion_detection_system'
        }
    })


if __name__ == '__main__':
    # host='0.0.0.0' is MANDATORY so the container accepts external traffic
    app.run(host='0.0.0.0', port=5000)

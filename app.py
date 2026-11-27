# app.py - Main Entry Point
import json
import os
from datetime import timedelta
from flask import Flask, g, has_request_context, request, session
from flask.sessions import SecureCookieSessionInterface
from werkzeug.middleware.proxy_fix import ProxyFix
from config import Config
from routes.dashboard import dashboard_bp
from routes.detection import detection_bp
from routes.history import history_bp
from routes.profile import profile_bp
from routes.reports import reports_bp
from routes.analytics import analytics_bp
from routes.auth import auth_bp, _set_user_session, generate_auth_token, verify_auth_token
from models.model_loader import get_model


class FlexibleSessionInterface(SecureCookieSessionInterface):
    """Use SameSite=None; Secure on HTTPS (iframes) and Lax on local HTTP."""

    @staticmethod
    def _is_https_request() -> bool:
        if not has_request_context():
            return False
        forwarded_proto = request.headers.get('X-Forwarded-Proto', '').split(',')[0].strip().lower()
        return request.is_secure or forwarded_proto == 'https'

    def get_cookie_secure(self, app):
        return self._is_https_request()

    def get_cookie_samesite(self, app):
        if self._is_https_request():
            return 'None'
        return 'Lax'


# Initialize Flask app
app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
app.config['SECRET_KEY'] = Config.SECRET_KEY
app.config['UPLOAD_FOLDER'] = Config.UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = Config.MAX_CONTENT_LENGTH
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.session_interface = FlexibleSessionInterface()

# Initialize folders
Config.init_folders()


@app.before_request
def hydrate_session_from_token():
    """Restore user session from signed token when iframe cookies are blocked."""
    if 'user_id' in session:
        return
    token = request.headers.get('X-Auth-Token') or request.args.get('auth_token')
    if not token:
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:].strip()
    if not token:
        return
    user = verify_auth_token(token)
    if user:
        _set_user_session(user)
        g.auth_token = token


@app.after_request
def inject_auth_token_helper(response):
    """Attach client-side token helper on authenticated HTML pages for iframe support."""
    if (
        'user_id' in session
        and response.status_code == 200
        and response.mimetype == 'text/html'
        and not response.direct_passthrough
    ):
        token = getattr(g, 'auth_token', None) or generate_auth_token(session['user_id'])
        has_session_cookie = bool(request.cookies.get(app.config.get('SESSION_COOKIE_NAME', 'session')))
        helper_script = f"""<script>
(function() {{
  var STORAGE_KEY = 'neurascan_token';
  var hasSessionCookie = {'true' if has_session_cookie else 'false'};
  var urlParams = new URLSearchParams(window.location.search);
  var token = urlParams.get('auth_token') || {json.dumps(token)};
  try {{
    if (token) sessionStorage.setItem(STORAGE_KEY, token);
    else token = sessionStorage.getItem(STORAGE_KEY);
  }} catch (e) {{}}
  if (hasSessionCookie && urlParams.has('auth_token') && window.history && window.history.replaceState) {{
    urlParams.delete('auth_token');
    var cleanQuery = urlParams.toString();
    var cleanUrl = window.location.pathname + (cleanQuery ? '?' + cleanQuery : '') + window.location.hash;
    window.history.replaceState(null, '', cleanUrl);
  }}
  var origFetch = window.fetch;
  if (origFetch && token) {{
    window.fetch = function(input, init) {{
      var url = typeof input === 'string' ? input : (input && input.url ? input.url : '');
      var isSameOrigin = url.startsWith('/') || url.startsWith(window.location.origin);
      if (isSameOrigin) {{
        init = init ? Object.assign({{}}, init) : {{}};
        var headers = new Headers(init.headers || (typeof Request !== 'undefined' && input instanceof Request ? input.headers : undefined));
        if (!headers.has('X-Auth-Token')) headers.set('X-Auth-Token', token);
        init.headers = headers;
        if (!init.credentials) init.credentials = 'same-origin';
      }}
      return origFetch.call(this, input, init);
    }};
  }}
  document.addEventListener('click', function(e) {{
    var link = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!link) return;
    var href = link.getAttribute('href');
    if (!href || !href.startsWith('/') || href.startsWith('//')) return;
    if (href === '/logout') {{
      try {{
        sessionStorage.removeItem(STORAGE_KEY);
        sessionStorage.removeItem('user');
      }} catch (err) {{}}
      return;
    }}
    if (!token) return;
    var parsed = new URL(href, window.location.origin);
    if (!parsed.searchParams.has('auth_token')) {{
      parsed.searchParams.set('auth_token', token);
      link.setAttribute('href', parsed.pathname + parsed.search + parsed.hash);
    }}
  }}, true);
}})();
</script>"""
        body = response.get_data(as_text=True)
        idx = body.lower().rfind('</body>')
        if idx != -1:
            body = body[:idx] + helper_script + body[idx:]
            response.set_data(body)
    return response


# Register Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(detection_bp)
app.register_blueprint(history_bp)
app.register_blueprint(profile_bp)
app.register_blueprint(reports_bp)
app.register_blueprint(analytics_bp)

if __name__ == '__main__':
    try:
        # Load model before starting server
        get_model()
        port = int(os.environ.get('PORT', 5000))
        print("\n" + "="*50)
        print("✓ NEUROSCAN AI IS READY!")
        print("="*50)
        print(f"✓ Server: http://localhost:{port}")
        print(f"✓ Dashboard: http://localhost:{port}/dashboard")
        print(f"✓ Detection: http://localhost:{port}/detection")
        print(f"✓ History: http://localhost:{port}/history")
        print(f"✓ Profile: http://localhost:{port}/profile")
        print(f"✓ Reports: http://localhost:{port}/reports")
        print(f"✓ Analytics: http://localhost:{port}/analytics")
        print("="*50)
        print("Press CTRL+C to stop\n")
        app.run(debug=False, host='0.0.0.0', port=port, threaded=True)
    except Exception as e:
        print(f"\n✗ Failed to start: {str(e)}")
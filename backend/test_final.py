import py_compile
py_compile.compile('d:/findzora/backend/api.py', doraise=True)
py_compile.compile('d:/findzora/backend/api_html.py', doraise=True)

from backend.api import (
    root, get_cameraman_portal, get_search_portal, get_master_documentation,
    favicon, get_logo, get_hero_bg, get_qr_png,
    get_database_structure, get_system_stats, get_query_list
)

# 1. Redirect
r = root()
assert r.status_code == 307
assert r.headers['location'] == '/search'

# 2. Cameraman 3 tabs
cm = get_cameraman_portal()
assert 'tabBtnCapture' in cm
assert 'tabBtnDataset' in cm
assert 'tabBtnQR' in cm
assert 'FindZora Cameraman' in cm
assert '6565' in cm

# 3. Search portal
sp = get_search_portal()
assert 'Saved Photographs' in sp
assert 'Be the man to capture' in sp
assert "id: 'gallery'" not in sp
assert "id: 'database'" not in sp

# 4. QR Endpoint
qr = get_qr_png()
assert qr.status_code == 200
assert qr.media_type == 'image/png'
assert len(qr.body) > 100

# 5. Docs
doc = get_master_documentation()
assert 'Version 6: Pro Cameraman Hub' in doc
assert 'Comprehensive Terms & Techniques Glossary' in doc

# 6. Database PIN
db = get_database_structure(pin='6565')
assert 'primary_dataset' in db['datasets']
assert len(db['datasets']) == 5

# 7. Stats
stats = get_system_stats()
assert stats['version'] == '6.0-final'

print('=== ALL 7 COMPREHENSIVE TESTS PASSED 100% ===')

import sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
print('App created OK')
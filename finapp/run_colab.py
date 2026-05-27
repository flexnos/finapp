"""
GOOGLE COLAB RUNNER
───────────────────
Paste this entire file into a single Colab cell and run it.
Make sure you have already run:
    !pip install -r requirements.txt
"""
import sys, os, nest_asyncio, uvicorn
from pyngrok import ngrok

# Add project to path
PROJECT_DIR = "/content/finapp"
sys.path.insert(0, PROJECT_DIR)
os.chdir(PROJECT_DIR)

nest_asyncio.apply()

# Start ngrok tunnel
public_url = ngrok.connect(8000)
print(f"\n{'='*55}")
print(f"  🌐  API live at : {public_url}")
print(f"  📖  Docs at     : {public_url}/docs")
print(f"  ✅  Health check: {public_url}/health")
print(f"{'='*55}\n")
print("Default roles created: admin | analyst | auditor | client")
print("Register a user → assign a role → login → use the API\n")

# Run server (blocks — this is intentional)
uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)

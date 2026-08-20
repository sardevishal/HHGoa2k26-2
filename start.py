#!/usr/bin/env python3
"""
VaaniRAG — Quick Start Script
Validates environment, checks index, starts the backend.
"""
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

def check():
    print("\n" + "="*60)
    print("  VaaniRAG — Environment Check")
    print("="*60)

    # Check .env
    env_path = Path(__file__).parent / "backend" / ".env"
    if not env_path.exists():
        print("\n❌ backend/.env not found!")
        print("   Copy .env.example to backend/.env and fill in your API keys.")
        return False

    # Check key packages
    missing = []
    for pkg in ["fastapi", "uvicorn", "pydantic", "httpx", "google.generativeai"]:
        try:
            __import__(pkg.replace("-", "_").replace(".", "."))
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"\n⚠ Missing packages: {', '.join(missing)}")
        print("  Run: pip install -r backend/requirements.txt --only-binary=:all:")
    else:
        print("\n✅ Core packages OK")

    # Check index
    index_path = Path(__file__).parent / "backend" / "data" / "index" / "index.faiss"
    if index_path.exists():
        print("✅ FAISS index found")
    else:
        print("\n⚠ FAISS index not found")
        print("  Run ingestion: cd backend && python -m app.rag.ingestion")
        print("  (This downloads the dataset and creates embeddings — ~30 min for 50k records)")

    print("\n" + "="*60)
    print("  To start:")
    print("  Backend:  cd backend && uvicorn app.main:app --reload --port 8000")
    print("  Frontend: cd frontend && npm run dev")
    print("="*60 + "\n")
    return True

if __name__ == "__main__":
    check()

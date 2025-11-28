"""OCR Agent - Main entry point for running the application."""
import os
import sys

def main():
    """Main entry point."""
    print("=" * 60)
    print("🔍 OCR Agent - Local Text & Formula Extraction")
    print("=" * 60)
    print()
    print("To start the application, run:")
    print()
    print("  1. Start PostgreSQL:")
    print("     docker-compose up -d")
    print()
    print("  2. Start Backend (in one terminal):")
    print("     cd backend && python -m uvicorn main:app --reload")
    print()
    print("  3. Start Frontend (in another terminal):")
    print("     cd frontend && npm install && npm run dev")
    print()
    print("Then open http://localhost:5173 in your browser.")
    print()
    print("=" * 60)


if __name__ == "__main__":
    main()

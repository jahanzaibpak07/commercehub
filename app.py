"""Launch with: python -m uvicorn app:app --reload"""
from engine import create_app
import project
app=create_app(project)

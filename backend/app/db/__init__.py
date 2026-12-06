"""Database client providers and lifecycle management."""

from app.db.firestore import FirestoreClientProvider, get_firestore_provider

__all__ = ["FirestoreClientProvider", "get_firestore_provider"]

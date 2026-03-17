from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime

from app.models.schemas import NoteCreate, NoteSearch
from app.database.mongodb import notes
from app.dependencies.get_current_user import get_current_user

router = APIRouter()

@router.post("/save-note")
def save_note(note: NoteCreate, user=Depends(get_current_user)):
    notes.insert_one({
        "email": user["email"],
        "title": note.title,
        "content": note.content,
        "created_at": datetime.utcnow()
    })
    return {"msg": "Note saved"}

@router.post("/search-note")
def search_note(data: NoteSearch, user=Depends(get_current_user)):
    note = notes.find_one({
        "email": user["email"],
        "title": data.title
    })

    if not note:
        raise HTTPException(status_code=404, detail="Note not found")

    return {
        "title": note["title"],
        "content": note["content"]
    }

@router.delete("/delete-note")
def delete_note(data: NoteSearch, user=Depends(get_current_user)):
    result = notes.delete_one({
        "email": user["email"],
        "title": data.title
    })

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Note not found")

    return {"msg": "Note deleted"}

@router.get("/all-notes")
def get_all_notes(user=Depends(get_current_user)):
    user_notes = notes.find({"email": user["email"]})
    result = []
    
    for note in user_notes:
        result.append({
            "title": note["title"],
            "content": note["content"]
        })
        
    return result

from flask import Blueprint, jsonify, request
from datetime import datetime
from src.models.note import Note, db

note_bp = Blueprint('note', __name__)

def parse_datetime(datetime_str):
    """Parse datetime string in ISO format"""
    if not datetime_str:
        return None
    try:
        # Remove timezone info if present
        if isinstance(datetime_str, str):
            # Remove 'Z' and timezone offsets like '+00:00'
            datetime_str = datetime_str.split('+')[0].split('Z')[0].strip()
        
        # Try to parse different formats
        for fmt in ['%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d']:
            try:
                return datetime.strptime(datetime_str, fmt)
            except ValueError:
                continue
        
        # Last resort: try fromisoformat if available
        if hasattr(datetime, 'fromisoformat'):
            return datetime.fromisoformat(datetime_str)
        
        return None
    except (ValueError, AttributeError, TypeError) as e:
        print(f"Error parsing datetime '{datetime_str}': {e}")
        return None

@note_bp.route('/notes', methods=['GET'])
def get_notes():
    """Get all notes, ordered by most recently updated"""
    notes = Note.query.order_by(Note.updated_at.desc()).all()
    return jsonify([note.to_dict() for note in notes])

@note_bp.route('/notes', methods=['POST'])
def create_note():
    """Create a new note"""
    try:
        data = request.json
        if not data or 'title' not in data or 'content' not in data:
            return jsonify({'error': 'Title and content are required'}), 400
        
        note = Note(title=data['title'], content=data['content'])
        
        # Parse note_date if provided
        if 'note_date' in data and data['note_date']:
            parsed_date = parse_datetime(data['note_date'])
            if parsed_date:
                note.note_date = parsed_date
        
        db.session.add(note)
        db.session.commit()
        return jsonify(note.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@note_bp.route('/notes/<int:note_id>', methods=['GET'])
def get_note(note_id):
    """Get a specific note by ID"""
    note = Note.query.get_or_404(note_id)
    return jsonify(note.to_dict())

@note_bp.route('/notes/<int:note_id>', methods=['PUT'])
def update_note(note_id):
    """Update a specific note"""
    try:
        note = Note.query.get_or_404(note_id)
        data = request.json
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        note.title = data.get('title', note.title)
        note.content = data.get('content', note.content)
        
        # Parse note_date if provided
        if 'note_date' in data:
            if data['note_date']:
                parsed_date = parse_datetime(data['note_date'])
                if parsed_date:
                    note.note_date = parsed_date
            else:
                note.note_date = None
        
        db.session.commit()
        return jsonify(note.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@note_bp.route('/notes/<int:note_id>', methods=['DELETE'])
def delete_note(note_id):
    """Delete a specific note"""
    try:
        note = Note.query.get_or_404(note_id)
        db.session.delete(note)
        db.session.commit()
        return '', 204
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@note_bp.route('/notes/search', methods=['GET'])
def search_notes():
    """Search notes by title or content"""
    query = request.args.get('q', '')
    if not query:
        return jsonify([])
    
    notes = Note.query.filter(
        (Note.title.contains(query)) | (Note.content.contains(query))
    ).order_by(Note.updated_at.desc()).all()
    
    return jsonify([note.to_dict() for note in notes])


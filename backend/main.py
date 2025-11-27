from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Dict
import json
import asyncio
from datetime import datetime

import database
import schemas
import engine
from database import SessionLocal, engine as db_engine

# Create DB tables
database.init_db()

app = FastAPI()

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, specify frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# WebSocket Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[int, WebSocket] = {}

    async def connect(self, websocket: WebSocket, session_id: int):
        await websocket.accept()
        self.active_connections[session_id] = websocket

    def disconnect(self, session_id: int):
        if session_id in self.active_connections:
            del self.active_connections[session_id]

    async def send_personal_message(self, message: str, session_id: int):
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_text(message)

    async def broadcast_log(self, session_id: int, log: schemas.TeamLog):
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_text(json.dumps({
                "type": "log",
                "data": log.dict()
            }, default=str))

manager = ConnectionManager()

# Store active tasks for cancellation
active_tasks: Dict[int, asyncio.Task] = {}

# REST Endpoints

@app.post("/api/sessions", response_model=schemas.Session)
def create_session(session: schemas.SessionCreate, db: Session = Depends(get_db)):
    db_session = database.Session(name=session.name, config=session.config.dict())
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session

@app.get("/api/sessions", response_model=List[schemas.Session])
def get_sessions(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    sessions = db.query(database.Session).order_by(database.Session.is_pinned.desc(), database.Session.created_at.desc()).offset(skip).limit(limit).all()
    return sessions

@app.get("/api/sessions/{session_id}", response_model=schemas.Session)
def get_session(session_id: int, db: Session = Depends(get_db)):
    db_session = db.query(database.Session).filter(database.Session.id == session_id).first()
    if db_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return db_session

@app.patch("/api/sessions/{session_id}", response_model=schemas.Session)
def update_session(session_id: int, payload: schemas.SessionUpdate, db: Session = Depends(get_db)):
    db_session = db.query(database.Session).filter(database.Session.id == session_id).first()
    if db_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if payload.name is not None:
        db_session.name = payload.name
    if payload.is_pinned is not None:
        db_session.is_pinned = payload.is_pinned
        
    db.commit()
    db.refresh(db_session)
    return db_session

@app.delete("/api/sessions/{session_id}")
def delete_session(session_id: int, db: Session = Depends(get_db)):
    db_session = db.query(database.Session).filter(database.Session.id == session_id).first()
    if db_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    
    db.delete(db_session)
    db.commit()
    return {"message": "Session deleted"}

@app.post("/api/summarize")
async def summarize(request: schemas.ChatRequest):
    # Create a temp config/model for summarization
    config = schemas.TeamConfig(summary_model="GPT-4o-mini")
    model = engine.Model(
        prompt="You are a helpful assistant. Summarize the following text concisely.",
        model_name=config.summary_model,
        config=config
    )
    summary = await engine.call_model(model, request.message)
    return {"message": summary}

@app.delete("/api/sessions/{session_id}/messages")
def clear_session_messages(session_id: int, db: Session = Depends(get_db)):
    db_session = db.query(database.Session).filter(database.Session.id == session_id).first()
    if db_session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Delete all messages for this session
    db.query(database.Message).filter(database.Message.session_id == session_id).delete()
    db.commit()
    return {"message": "Session context cleared"}

@app.post("/api/sessions/{session_id}/stop")
async def stop_generation(session_id: int):
    if session_id in active_tasks:
        task = active_tasks[session_id]
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        del active_tasks[session_id]
        return {"message": "Generation stopped"}
    return {"message": "No active generation found"}

# WebSocket Endpoint for Chat
@app.websocket("/ws/chat/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: int, db: Session = Depends(get_db)):
    await manager.connect(websocket, session_id)
    try:
        while True:
            try:
                data = await websocket.receive_text()
                # Expecting JSON: {"message": "User input"}
                try:
                    payload = json.loads(data)
                    user_message = payload.get("message")
                except:
                    user_message = data

                if not user_message:
                    continue

                # 1. Save User Message
                db_msg = database.Message(session_id=session_id, role="user", content=user_message)
                db.add(db_msg)
                db.commit()
                
                # 2. Generate chat name if this is the first message
                db_session = db.query(database.Session).filter(database.Session.id == session_id).first()
                message_count = db.query(database.Message).filter(database.Message.session_id == session_id).count()
                
                if message_count == 1:  # First message, generate a name
                    try:
                        # Use a fast model to generate a concise title
                        name_response = await engine.client.chat.completions.create(
                            model="GPT-4o-mini",
                            messages=[
                                {"role": "system", "content": "Generate a concise 3-5 word title for this chat based on the user's message. Only output the title, nothing else."},
                                {"role": "user", "content": user_message}
                            ],
                            temperature=0.7,
                            max_tokens=20
                        )
                        generated_name = name_response.choices[0].message.content.strip()
                        db_session.name = generated_name
                        db.commit()
                    except Exception as e:
                        print(f"Failed to generate chat name: {e}")
                        # Keep default name if generation fails

                # 3. Load Session Config
                db_session = db.query(database.Session).filter(database.Session.id == session_id).first()
                config_data = db_session.config
                config = schemas.TeamConfig(**config_data)

                # 4. Define Callback for Real-time Updates
                loop = asyncio.get_event_loop()
                
                def safe_callback(source, target, content):
                    # Save to DB
                    with SessionLocal() as log_db:
                        log_entry = database.TeamLog(
                            session_id=session_id,
                            source=source,
                            target=target,
                            content=content
                        )
                        log_db.add(log_entry)
                        log_db.commit()
                        log_db.refresh(log_entry)
                        
                        # Send WS update
                        asyncio.run_coroutine_threadsafe(
                            manager.broadcast_log(session_id, schemas.TeamLog.from_orm(log_entry)),
                            loop
                        )

                # 5. Define the async processing function
                async def process_request():
                    try:
                        is_first_message = (message_count == 1)
                        
                        if is_first_message:
                            # First message: Build team and run full cycle
                            safe_callback("System", "PromptCreator", "First message - building AI team...")
                            
                            team = await engine.create_team_from_request(
                                user_request=user_message,
                                config=config,
                                event_callback=safe_callback
                            )
                            
                            final_response = await engine.run_team_cycle(
                                team=team,
                                user_message=user_message,
                                event_callback=safe_callback
                            )
                            
                            # Store team prompts in session config for reuse
                            # We must create a new dict to ensure SQLAlchemy detects the change
                            new_config = dict(db_session.config)
                            new_config['team_prompts'] = {
                                'manager': team.members[0].prompt,
                                'e1': team.members[1].prompt,
                                'e2': team.members[2].prompt,
                                'e3': team.members[3].prompt
                            }
                            db_session.config = new_config
                            db.commit()
                            
                        else:
                            # Follow-up message: Use manager-only cycle
                            safe_callback("System", "Manager", "Follow-up message - manager handling...")
                            
                            # Rebuild team from stored prompts
                            team_prompts = db_session.config.get('team_prompts', {})
                            
                            if team_prompts:
                                # Recreate team from stored prompts
                                manager_instance = engine.Manager(prompt=team_prompts['manager'], config=config, event_callback=safe_callback)
                                e1_instance = engine.Employee(prompt=team_prompts['e1'], config=config, event_callback=safe_callback)
                                e2_instance = engine.Employee(prompt=team_prompts['e2'], config=config, event_callback=safe_callback)
                                e3_instance = engine.Employee(prompt=team_prompts['e3'], config=config, event_callback=safe_callback)
                                team = engine.Group(members=[manager_instance, e1_instance, e2_instance, e3_instance])
                            else:
                                # Fallback: rebuild team if prompts not found
                                safe_callback("System", "PromptCreator", "Team prompts not found - rebuilding team...")
                                team = await engine.create_team_from_request(
                                    user_request=user_message,
                                    config=config,
                                    event_callback=safe_callback
                                )
                            
                            # Get conversation history for context
                            messages = db.query(database.Message).filter(
                                database.Message.session_id == session_id
                            ).order_by(database.Message.created_at).all()
                            
                            conversation_history = "\n".join([
                                f"{msg.role.upper()}: {msg.content}" 
                                for msg in messages[:-1]  # Exclude the current message
                            ])
                            
                            # Run manager-only cycle
                            final_response = await engine.run_manager_only_cycle(
                                team=team,
                                user_message=user_message,
                                conversation_history=conversation_history,
                                event_callback=safe_callback
                            )
                        
                        print(f"\n{'='*80}")
                        print(f"✅ FINAL RESPONSE GENERATED")
                        print(f"{'='*80}")
                        print(f"Response length: {len(final_response)} characters")
                        print(f"Response preview: {final_response[:200]}...")
                        print(f"{'='*80}\n")

                        # 6. Save Assistant Message
                        print(f"[DEBUG] Saving final response: {final_response[:100]}...")
                        db_resp = database.Message(session_id=session_id, role="assistant", content=final_response)
                        db.add(db_resp)
                        db.commit()

                        # 7. Send Final Response via WS
                        print("[DEBUG] Sending final response via WebSocket...")
                        await websocket.send_text(json.dumps({
                            "type": "message",
                            "data": {
                                "role": "assistant",
                                "content": final_response
                            }
                        }))

                    except asyncio.CancelledError:
                        print(f"[Task] Generation cancelled for session {session_id}")
                        # Silently handle cancellation (e.g. navigation away)
                        raise
                    except Exception as e:
                        print(f"Error in processing loop: {e}")
                        import traceback
                        traceback.print_exc()
                        await websocket.send_text(json.dumps({
                            "type": "message",
                            "data": {
                                "role": "assistant",
                                "content": f"**Error:** An unexpected error occurred: {str(e)}"
                            }
                        }))
                    finally:
                        if session_id in active_tasks:
                            del active_tasks[session_id]

                # Create and store the task
                task = asyncio.create_task(process_request())
                active_tasks[session_id] = task
                
                # Wait for task to complete, but allow it to be cancelled externally
                try:
                    await task
                except asyncio.CancelledError:
                    # Task was cancelled, loop continues to accept new messages
                    pass
            
            except WebSocketDisconnect:
                raise
            except Exception as e:
                print(f"Error in websocket loop: {e}")
                import traceback
                traceback.print_exc()
                break

    except WebSocketDisconnect:
        manager.disconnect(session_id)
        # Do NOT cancel the task on disconnect. Let it finish in the background.
        # if session_id in active_tasks:
        #     active_tasks[session_id].cancel()
        #     del active_tasks[session_id]

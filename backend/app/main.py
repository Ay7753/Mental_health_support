import base64
import uuid
import os
from dotenv import load_dotenv
import google.generativeai as genai
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import whisper
from pydub import AudioSegment
from .data.prompts.diseases_list import diseases_list, paitent_list
from pydantic import BaseModel
from .data.prompts.system_prompts import persona_data
from .data.prompts.prompt_details import get_prompt, get_prompt_for_student_report, get_prompt_for_summary
from .models.user import DiseaseRequest, UserQuery, StudentReportRequest


load_dotenv()
print("GOOGLE_API_KEY", os.getenv("GOOGLE_API_KEY"))

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
# model = genai.GenerativeModel("gemini-pro")
model = genai.GenerativeModel("gemini-1.5-flash")
chat = model.start_chat(history=[])

# Load Whisper model once for transcription
print("Loading Whisper model...")
whisper_model = whisper.load_model("base")
print("Whisper model loaded successfully!")

app = FastAPI()
message_history = []

# Allow CORS from all origins (customize for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/diseases_list")
async def get_diseases_list():
    return {"list": diseases_list}

@app.get("/paitent_list")
async def get_paitent_list():
    return {"list": paitent_list}

@app.post("/patients_by_disease")
async def get_patients_by_disease(request: DiseaseRequest):
    filtered_patients = [patient for patient in paitent_list if patient["disease_id"] == request.disease_id]
    
    if not filtered_patients:
        return JSONResponse(status_code=404, content={"message": f"No patients found for disease ID '{request.disease_id}'"})
    
    return {"patients": filtered_patients}

@app.post("/chat")
async def chat_with_patient(user_query: UserQuery):
    if not user_query.patient_name or not user_query.condition:
        return JSONResponse(content={"error": "Missing patient_name or condition in request."}, status_code=400)

    # Step 1: Get condition data
    condition_data = persona_data.get(user_query.condition)
    if not condition_data:
        return JSONResponse(content={"error": f"Condition '{user_query.condition}' not found."}, status_code=404)

    # Step 2: Find the specific patient under that condition
    patient_list = condition_data.get("patients", [])
    patient = next((p for p in patient_list if p["name"].lower() == user_query.patient_name.lower()), None)

    if not patient:
        return JSONResponse(content={"error": f"Patient '{user_query.patient_name}' not found under condition '{user_query.condition}'."}, status_code=404)

    # Step 3: Create the prompt from patient data
    symptoms_str = ", ".join(condition_data.get("symptoms", []))
    full_prompt = get_prompt(patient, user_query, symptoms_str)

    try:
        response = await get_completion(full_prompt)
        message_history.append({"patient": {response}, "doctor": {user_query.message}})

        print("Response from LLM:", response)
        return JSONResponse(content={"response": response}, status_code=200)
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.post("/generate_student_report")
async def generate_student_report(user_query: StudentReportRequest):
    try:
        patient = user_query.patient
        conversation_json = user_query.conversation_json

        if not patient.name or not patient.condition:
            return JSONResponse(content={"error": "Missing patient name or condition."}, status_code=400)

        symptoms_str = "Not specified"

        prompt = get_prompt_for_student_report(patient, symptoms_str, conversation_json)
        print("Prompt Sent to LLM:", prompt)

        response = await get_report(prompt)
        return JSONResponse(content={"response": response}, status_code=200)

    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)
    
@app.post("/generate_summary")
async def generate_summary(user_query: StudentReportRequest):
    try:
        patient = user_query.patient
        conversation_json = user_query.conversation_json

        if not patient.name or not patient.condition:
            return JSONResponse(content={"error": "Missing patient name or condition."}, status_code=400)

        symptoms_str = "Not specified"

        prompt = get_prompt_for_summary(patient, conversation_json)
        print("Prompt Sent to LLM:", prompt)

        response = await get_report(prompt)
        return JSONResponse(content={"response": response}, status_code=200)

    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)
    

async def get_completion(prompt):
    response = model.generate_content(prompt, generation_config = genai.GenerationConfig(max_output_tokens=100,temperature=0.1))
    print("response is ==============>",response)
    print("response is ==============>",response.text)
    return response.text.strip()

async def get_report(prompt):
    response = model.generate_content(prompt, generation_config = genai.GenerationConfig(temperature=0.1))
    print("response is ==============>",response)
    print("response is ==============>",response.text)
    return response.text.strip()



@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Client connected via WebSocket")

    try:
        while True:
            data = await websocket.receive_text()
            import json
            payload = json.loads(data)

            if payload["type"] == "audio_blob":
                base64_audio = payload["data"]
                voice_type = payload.get("voice", "female")

                # Save audio to temporary file
                filename = f"temp_{uuid.uuid4().hex}.wav"
                audio_data = base64.b64decode(base64_audio)
                with open(filename, "wb") as f:
                    f.write(audio_data)

                # Convert format if needed
                try:
                    audio = AudioSegment.from_file(filename)
                    audio.export(filename, format="wav")
                except Exception as e:
                    print("Audio conversion error:", e)

                # Transcribe with Whisper
                try:
                    print(f"Starting transcription for {filename}...")
                    result = whisper_model.transcribe(filename)
                    transcribed_text = result["text"].strip()
                    print("Transcription:", transcribed_text)
                    await websocket.send_json({
                        "type": "transcription",
                        "text": transcribed_text,
                        "voice": voice_type
                    })
                except Exception as e:
                    print("Transcription error:", e)
                    await websocket.send_json({
                        "type": "error",
                        "text": f"Transcription failed: {str(e)}"
                    })

                # Clean up
                try:
                    os.remove(filename)
                except:
                    pass

    except WebSocketDisconnect:
        print("WebSocket client disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
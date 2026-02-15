
import os
import httpx
import asyncio
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("ELEVENLABS_API_KEY")
BASE_URL = "https://api.elevenlabs.io/v1"

async def create_voice(name, description, gender, accent, age):
    headers = {
        "xi-api-key": API_KEY,
        "Content-Type": "application/json"
    }
    
    # 1. Generate Voice Design Previews
    design_url = f"{BASE_URL}/voice-generation/generate-voice"
    payload = {
        "voice_description": description,
        "gender": gender,
        "accent": accent,
        "age": age,
        "accent_strength": 1.0,
        "text": "This is a much longer preview text to satisfy the ElevenLabs API requirement. We are designing a high-quality voice that will be used for professional narration and AI avatar video synthesis. It needs to sound natural and clear."
    }
    
    print(f"Generating preview for {name}...")
    async with httpx.AsyncClient() as client:
        response = await client.post(design_url, headers=headers, json=payload, timeout=60)
        print(f"Preview Response Status: {response.status_code}")
        
        if response.status_code != 200:
            print(f"Failed to generate preview for {name}: {response.text}")
            return None
        
        # Check potential header names
        generated_voice_id = response.headers.get("generated-voice-id") or response.headers.get("generated_voice_id") or response.headers.get("Generated-Voice-Id") or response.headers.get("X-Generated-Voice-Id")
        
        if not generated_voice_id:
            print(f"Could not find generated-voice-id for {name}. Headers: {dict(response.headers)}")
            return None
        
        print(f"Generated Voice ID for {name}: {generated_voice_id}")
        
        # 2. Create the Voice from the Generated ID
        create_url = f"{BASE_URL}/voice-generation/create-voice"
        create_payload = {
            "voice_name": name,
            "voice_description": description,
            "generated_voice_id": generated_voice_id
        }
        
        print(f"Creating voice {name}...")
        response = await client.post(create_url, headers=headers, json=create_payload)
        if response.status_code != 200:
            print(f"Failed to create voice {name}: {response.text}")
            return None
        
        voice_data = response.json()
        print(f"Successfully created {name}! Voice ID: {voice_data.get('voice_id')}")
        return voice_data.get('voice_id')

async def main():
    voices_to_create = [
        # name, description, gender, accent, age
        ("English Male (Deep)", "Middle-aged American man with a deep, authoritative yet warm voice", "male", "american", "middle_aged"),
        ("English Female (Clear)", "Young American woman with a clear, energetic, and professional voice", "female", "american", "young"),
        ("Arabic Male (Formal)", "Middle-aged man speaking Arabic with a formal, resonant, and calm voice", "male", "american", "middle_aged"),
        ("Arabic Female (Soft)", "Young woman speaking Arabic with a soft, melodic, and friendly voice", "female", "american", "young")
    ]
    
    for name, desc, gender, accent, age in voices_to_create:
        await create_voice(name, desc, gender, accent, age)

if __name__ == "__main__":
    asyncio.run(main())

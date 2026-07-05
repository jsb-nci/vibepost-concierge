# Save inside vibepost-concierge/run_pipeline.py
import os
import sys
import json
import time
import asyncio
from dotenv import load_dotenv

from google.adk.runners import InMemoryRunner
from google.genai import types
from google.genai.errors import ServerError, ClientError  # Added ClientError tracking
from vibe_post_agent.agent import root_agent
from vibe_post_agent.image_processor import process_and_sanitize_image

load_dotenv()

async def run_content_pipeline():
    print("🎬 Initializing VibePost Concierge Production Pipeline...")
    
    print("\n❓ Where do you want to post today?")
    print("1. 📸 Instagram (Focuses on festive, personal, and lifestyle photos like diyas)")
    print("2. 👔 LinkedIn (Focuses on technical screenshots, code, and terminal errors)")
    
    user_choice = input("\nEnter choice (1 or 2): ").strip()
    
    if user_choice == "1":
        selected_platform = "INSTAGRAM"
        print("🎯 Sorting for Instagram Lifestyle Content...")
    elif user_choice == "2":
        selected_platform = "LINKEDIN"
        print("🎯 Sorting for LinkedIn Technical Content...")
    else:
        print("❌ Invalid selection. Defaulting to Instagram.")
        selected_platform = "INSTAGRAM"

    input_dir = os.path.abspath("./input_gallery")
    output_dir = os.path.abspath("./final_post_bundle")
    
    runner = InMemoryRunner(agent=root_agent, app_name='vibepost_pipeline')
    session = await runner.session_service.create_session(app_name='vibepost_pipeline', user_id='dev')
    
    query_text = f"Execute your tools to discover, curate, and scan my gallery files. The user wants to post on: {selected_platform}."
    query_content = types.Content(
        role='user',
        parts=[types.Part.from_text(text=query_text)]
    )
    
    max_retries = 3
    base_delay = 8
    raw_agent_response = ""
    success = False
    data = {}
    
    for attempt in range(1, max_retries + 1):
        try:
            print(f"\n🧠 Agent is separating and analyzing your files (Attempt {attempt}/{max_retries})...")
            raw_agent_response = ""
            
            for event in runner.run(user_id='dev', session_id=session.id, new_message=query_content):
                if event.content and event.content.parts and event.content.parts[0].text:
                    raw_agent_response += event.content.parts[0].text
            
            if not raw_agent_response.strip():
                raise ValueError("Empty stream response returned from background execution worker thread.")
                
            data = json.loads(raw_agent_response.strip())
            success = True
            break
            
        except (ServerError, ClientError, ValueError, json.JSONDecodeError) as e:
            error_str = str(e)  # Resolves NameError context constraint
            if attempt < max_retries:
                wait_time = base_delay * attempt
                print(f"⚠️ Connection interrupted: {error_str[:80]}...")
                print(f"   Pacing framework active: Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                print(f"\n❌ All {max_retries} execution pipelines dropped due to persistent backend limits.")
                
    if not success:
        print("Build sequence dropped. Clear out your rate windows or try a shorter photo batch.")
        return

    security = data.get("security_flags", {})
    if not security.get("is_safe", True):
        print("\n🛑 [CRITICAL PRIVACY WARNING] Security boundaries violated!")
        print(f"⚠️ Flagged Reason: {security.get('issues_found', 'Sensitive strings exposed.')}")
        print("Build sequence dropped to prevent credentials exposure.")
        sys.exit(1)
        
    print("\n✅ Verification Successful: No visible security credentials leaked.")
    selected_files = data.get("selected_images", [])
    print(f"🎯 Selected Assets for Production: {selected_files}")
    
    for filename in selected_files:
        matching_source_path = os.path.join(input_dir, filename)
        if os.path.exists(matching_source_path):
            process_and_sanitize_image(matching_source_path, output_dir)
            
    caption_md_path = os.path.join(output_dir, "captions.md")
    with open(caption_md_path, "w", encoding="utf-8") as out_f:
        out_f.write(f"# 📝 VibePost Production Bundle [{selected_platform}]\n\n")
        out_f.write(f"### 🎯 Narrative Curation Rationale\n{data.get('story_rationale')}\n\n")
        out_f.write(f"---\n\n## 📝 Ready-to-Copy Post Caption\n\n{data.get('optimized_copy')}\n")
        
    print(f"\n✨ Success! Finalized production bundle exported to: {output_dir}")

if __name__ == "__main__":
    asyncio.run(run_content_pipeline())
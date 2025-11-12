import yaml
import os
import json
import random
import datetime
from openai import OpenAI
from templates.prompts import PromptTemplates

# --- CONFIGURATION ---
SCENARIOS_FILE = "data_synthesis/scenarios/scenarios.yaml"

GENERATED_SCENES_DIR = "data_synthesis/generated_scenes"
OUTPUT_DIR = "data_synthesis/output"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "train_data.jsonl")

# --- LLM API CONFIGURATION ---

# IMPORTANT: Replace "YOUR_API_KEY" with your actual API key (appId).
client = OpenAI(
    api_key = "1637742221455659024",
    base_url = "https://aigc.sankuai.com/v1/openai/native"
)

def call_llm_api(prompt: str, temperature: float = 0.7, max_tokens: int = 2000) -> str:
    """
    Calls the specified LLM API to get a response.

    Args:
        prompt: The input prompt for the LLM.
        temperature: The creativity of the response.

    Returns:
        The LLM's response as a string.
    """
    print("--- Sending Prompt to LLM API ---")
    # Abridged prompt for cleaner logs
    # print(prompt[:400] + "...")
    print("-------------------------------------")
    
    try:
        result = client.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            stream=False,
            temperature=temperature,
            max_tokens=max_tokens  # 添加可配置的token限制
        )
        response_text = result.choices[0].message.content
        print("--- LLM Response Received ---")
        return response_text
    except Exception as e:
        print(f"!!! ERROR: An error occurred while calling the LLM API: {e} !!!")
        # Re-raise the exception to make it fail explicitly if API key is not set or other API error occurs
        raise e

# --- STAGE 2: SCENE EXPANSION ---

def generate_scene(scenario: dict, scene_prompt_template: str) -> dict:
    """Generates a detailed scene using the LLM. 
    
    Args:
        scenario: A scenario object from the scenarios.yaml file.
        scene_prompt_template: The prompt template for scene generation.

    Returns:
        A dictionary representing the detailed scene.
    """
    print(f"\n--- STAGE 2: Generating scene for scenario: {scenario['name']} ---")
    
    # Populate placeholders
    # 提前生成entity values
    format_params = {
        'scenario_description': scenario['description'],
        'scenario_name': scenario['name'],
        'task_description_template': scenario['task_description_template'],
        'initial_user_query_template': scenario['initial_user_query_template'],
        'external_info_key': scenario['external_info_key'],
        'rejection_reason_template': scenario['rejection_reason_template'],
        'trigger_template': scenario['trigger_template']
    }

    # 为entity_placeholders填充随机值
    for key, values in scenario.get('entity_placeholders', {}).items():
        if scenario['name'] == 'flight_booking' and key == 'location':
            # 从location中随机选2个
            values = random.sample(values, 2)
            format_params['departure'], format_params['destination'] = values[0], values[1]
        else:
            format_params[key] = random.choice(values)
    
    # 一次性format完成所有替换
    prompt = scene_prompt_template.format(**format_params)
    with open('a.txt', 'a') as f:
        f.write(prompt)

    # Call the LLM
    llm_response = call_llm_api(prompt)

    try:
        # The LLM might return the JSON within a code block
        if '```json' in llm_response:
            llm_response = llm_response.split('```json')[1].split('```')[0].strip()
        scene_data = json.loads(llm_response)
        print("Successfully generated and parsed scene.")
        return scene_data
    except (json.JSONDecodeError, IndexError) as e:
        print(f"Error: Could not parse scene from LLM response. {e}")
        print(f"LLM Response was:\n{llm_response}")
        return None

# --- STAGE 3: DIALOGUE GENERATION ---

def generate_dialogue(scene_data: dict, dialogue_prompt_template: str, max_retries: int = 3) -> dict:
    """Generates a full dialogue conversation from a detailed scene.
    
    Args:
        scene_data: A dictionary containing the detailed scene information.
        dialogue_prompt_template: The prompt template for dialogue generation.
        max_retries: Maximum number of retry attempts.

    Returns:
        A dictionary representing the final conversation data.
    """
    print(f"\n--- STAGE 3: Generating dialogue for scene: {scene_data['scenario_name']} ---")
    
    # Avoid str.format on a template that contains many literal braces; only replace the intended token
    scene_json_str = json.dumps(scene_data, indent=2)
    prompt = dialogue_prompt_template.replace("{scene_json}", scene_json_str)
    
    for attempt in range(max_retries):
        try:
            # 增加最大token数以避免响应被截断
            result = client.chat.completions.create(
                model="gpt-4.1",
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                stream=False,
                temperature=0.2,
                max_tokens=4000  # 增加token限制
            )
            llm_response = result.choices[0].message.content
            
            # 改进的JSON提取逻辑
            dialogue_data = _extract_and_parse_json(llm_response)
            if dialogue_data:
                print("Successfully generated and parsed dialogue.")
                return dialogue_data
            else:
                print(f"Attempt {attempt + 1} failed: Invalid JSON structure")
                
        except Exception as e:
            print(f"Attempt {attempt + 1} failed with error: {e}")
            
        if attempt < max_retries - 1:
            print(f"Retrying... ({attempt + 2}/{max_retries})")
    
    print("All attempts failed to generate valid dialogue.")
    return None

def _extract_and_parse_json(llm_response: str) -> dict:
    """Extract and parse JSON from LLM response with better error handling."""
    try:
        # 提取JSON内容
        if '```json' in llm_response:
            llm_response = llm_response.split('```json')[1].split('```')[0].strip()
        elif '```' in llm_response:
            llm_response = llm_response.split('``[')[1].split('](file://data_synthesis/synthesis.py#96#54)``')[0].strip()
        
        # 找到完整的JSON对象
        if not llm_response.strip().startswith('{'):
            start = llm_response.find('{')
            if start == -1:
                return None
            llm_response = llm_response[start:]
        
        # 尝试找到匹配的结束花括号
        brace_count = 0
        end_pos = -1
        for i, char in enumerate(llm_response):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    end_pos = i
                    break
        
        if end_pos != -1:
            llm_response = llm_response[:end_pos + 1]
        
        # 解析JSON
        dialogue_data = json.loads(llm_response)
        
        # 验证必要的结构
        if "conversations" in dialogue_data and isinstance(dialogue_data["conversations"], list):
            return dialogue_data
        else:
            print("JSON structure validation failed: missing 'conversations' key")
            return None
            
    except (json.JSONDecodeError, IndexError) as e:
        print(f"JSON parsing error: {e}")
        print(f"Problematic response: {llm_response[:500]}...")
        return None

# --- MAIN EXECUTION ---

def main(num_samples_per_scenario: int = 1):
    """Main function to run the data synthesis pipeline.
    
    Args:
        num_samples_per_scenario: How many dialogues to generate for each scenario.
    """
    print("Starting data synthesis pipeline...")

    # Load scenarios and prompt templates
    with open(SCENARIOS_FILE, 'r') as f:
        scenarios = yaml.safe_load(f)

    product_recommed_template = PromptTemplates.PRODUCT_RECOMMEND
    job_search_template = PromptTemplates.JOB_SEARCH
    flight_booking_template = PromptTemplates.FLIGHT_BOOKING
    consult_followup_template = PromptTemplates.CONSULT_FOLLOWUP_TIME
    templates = [product_recommed_template, job_search_template, flight_booking_template, consult_followup_template]

    dialogue_prompt_template = PromptTemplates.DIALOGUE_GENERATION

    # Create a timestamped subdirectory under GENERATED_SCENES_DIR and OUTPUT_DIR
    timestamp = datetime.datetime.now().strftime("%m%d_%H%M")

    generated_scenes_subdir = os.path.join(GENERATED_SCENES_DIR, timestamp)
    os.makedirs(generated_scenes_subdir, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Update the OUTPUT_FILE and GENERATED_SCENES_DIR to point to the timestamped directory
    OUTPUT_FILE = os.path.join(OUTPUT_DIR, f"train_data_{timestamp}.jsonl")
    
    total_generated = 0
    for scenario, template in zip(scenarios,templates):
        for i in range(num_samples_per_scenario):
            print(f"\n========================================================")
            print(f"Generating sample {i+1}/{num_samples_per_scenario} for scenario: {scenario['name']}")
            print(f"========================================================")

            # Stage 2: Generate a detailed scene
            scene_data = generate_scene(scenario, template)
            if not scene_data:
                print("Skipping this sample due to scene generation error.")
                continue
            
            # Save the intermediate scene for debugging
            scene_filename = os.path.join(generated_scenes_subdir, f"{scenario['name']}_{i+1}.json")
            with open(scene_filename, 'w') as f:
                json.dump(scene_data, f, indent=2)

            # Stage 3: Generate the final dialogue
            dialogue_data = generate_dialogue(scene_data, dialogue_prompt_template)
            if not dialogue_data:
                print("Skipping this sample due to dialogue generation error.")
                continue

            # Append the final data to the output file
            with open(OUTPUT_FILE, 'a') as f:
                f.write(json.dumps(dialogue_data) + '\n')
            
            total_generated += 1
            print(f"Successfully generated and saved sample {total_generated}.")

    print(f"\nPipeline finished. Generated {total_generated} samples in {OUTPUT_FILE}")

if __name__ == '__main__':
    # You can change the number of samples to generate per scenario here
    main(num_samples_per_scenario=1)